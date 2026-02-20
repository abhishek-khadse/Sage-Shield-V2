from flask import Blueprint, request, jsonify
from ..models.predictor_secure import predict, get_model_info
from ..services.auth_service import require_auth
from ..schemas.request_schemas import PredictionRequest, ErrorResponse
from ..repositories.user_repository import UserRepository
from ..models.database import get_db_session, PredictionLog
from pydantic import ValidationError
from datetime import datetime

prediction_bp = Blueprint('prediction', __name__, url_prefix='/api')

@prediction_bp.route('/predict', methods=['POST'])
@require_auth
def make_prediction():
    """Make a prediction using the ML model"""
    try:
        data = request.get_json()
        prediction_data = PredictionRequest(**data)
        
        # Make prediction
        result = predict(prediction_data.features)
        
        # Log prediction for audit
        session = get_db_session()
        try:
            prediction_log = PredictionLog(
                user_id=request.current_user['id'],
                features=str(prediction_data.features),  # Store as JSON string
                prediction=result['prediction'],
                confidence=result['confidence'],
                ip_address=request.remote_addr
            )
            session.add(prediction_log)
            session.commit()
        except Exception as log_error:
            # Log error but don't fail the prediction
            request.current_app.logger.error(f"Failed to log prediction: {str(log_error)}")
        finally:
            session.close()
        
        return jsonify({
            'data': result,
            'status': 'success'
        }), 200
        
    except ValidationError as e:
        return jsonify({
            'error': 'Validation error',
            'details': str(e),
            'status': 'error'
        }), 400
    except Exception as e:
        error_msg = str(e)
        
        # Handle specific model errors
        if "Model is not available" in error_msg:
            return jsonify({
                'error': 'Model is not available',
                'details': 'The ML model is currently not loaded',
                'status': 'error'
            }), 503
        elif "Feature count mismatch" in error_msg:
            return jsonify({
                'error': 'Invalid features',
                'details': error_msg,
                'status': 'error'
            }), 400
        else:
            return jsonify({
                'error': 'Prediction failed',
                'details': error_msg,
                'status': 'error'
            }), 500

@prediction_bp.route('/model/info', methods=['GET'])
@require_auth
def get_model_information():
    """Get information about the loaded model"""
    try:
        model_info = get_model_info()
        
        return jsonify({
            'data': model_info,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get model information',
            'details': str(e),
            'status': 'error'
        }), 500

@prediction_bp.route('/predictions/history', methods=['GET'])
@require_auth
def get_prediction_history():
    """Get prediction history for current user"""
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)  # Max 100 per page
        
        session = get_db_session()
        
        # Query predictions for current user
        query = session.query(PredictionLog).filter(
            PredictionLog.user_id == request.current_user['id']
        ).order_by(PredictionLog.timestamp.desc())
        
        # Paginate
        total = query.count()
        predictions = query.offset((page - 1) * per_page).limit(per_page).all()
        
        result = []
        for pred in predictions:
            result.append({
                'id': pred.id,
                'features': pred.features,
                'prediction': pred.prediction,
                'confidence': pred.confidence,
                'timestamp': pred.timestamp.isoformat(),
                'ip_address': pred.ip_address
            })
        
        session.close()
        
        return jsonify({
            'data': {
                'predictions': result,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': (total + per_page - 1) // per_page
                }
            },
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get prediction history',
            'details': str(e),
            'status': 'error'
        }), 500

@prediction_bp.route('/predictions/stats', methods=['GET'])
@require_auth
def get_prediction_stats():
    """Get prediction statistics for current user"""
    try:
        session = get_db_session()
        
        # Get stats for current user
        total_predictions = session.query(PredictionLog).filter(
            PredictionLog.user_id == request.current_user['id']
        ).count()
        
        # Get predictions by class
        malicious_count = session.query(PredictionLog).filter(
            PredictionLog.user_id == request.current_user['id'],
            PredictionLog.prediction == 1
        ).count()
        
        benign_count = total_predictions - malicious_count
        
        # Get average confidence
        from sqlalchemy import func
        avg_confidence = session.query(func.avg(PredictionLog.confidence)).filter(
            PredictionLog.user_id == request.current_user['id']
        ).scalar()
        
        # Get recent activity (last 7 days)
        from datetime import timedelta
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_predictions = session.query(PredictionLog).filter(
            PredictionLog.user_id == request.current_user['id'],
            PredictionLog.timestamp >= week_ago
        ).count()
        
        session.close()
        
        stats = {
            'total_predictions': total_predictions,
            'malicious_predictions': malicious_count,
            'benign_predictions': benign_count,
            'average_confidence': float(avg_confidence) if avg_confidence else 0.0,
            'recent_predictions_7days': recent_predictions,
            'malicious_rate': (malicious_count / total_predictions * 100) if total_predictions > 0 else 0.0
        }
        
        return jsonify({
            'data': stats,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get prediction statistics',
            'details': str(e),
            'status': 'error'
        }), 500
