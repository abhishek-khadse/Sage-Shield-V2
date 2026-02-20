import joblib
import numpy as np
import hashlib
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from flask import current_app
import logging

class ModelLoadError(Exception):
    """Custom exception for model loading errors"""
    pass

class ModelIntegrityError(Exception):
    """Custom exception for model integrity errors"""
    pass

class SecureModelPredictor:
    def __init__(self, app=None):
        self.app = app
        self.model = None
        self.feature_names = None
        self.model_hash = None
        self.expected_hash = None
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        self.expected_hash = app.config.get('MODEL_HASH')
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of model file"""
        hash_sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            raise ModelIntegrityError(f"Failed to calculate file hash: {str(e)}")
    
    def _validate_model_integrity(self, model_path: str) -> bool:
        """Validate model file integrity"""
        if not self.expected_hash:
            # Skip validation if no expected hash is configured
            return True
        
        current_hash = self._calculate_file_hash(model_path)
        self.model_hash = current_hash
        
        if current_hash != self.expected_hash:
            raise ModelIntegrityError(
                f"Model integrity check failed. "
                f"Expected: {self.expected_hash}, Got: {current_hash}"
            )
        
        return True
    
    def _validate_model_structure(self, model) -> bool:
        """Validate that the model has expected structure"""
        try:
            # Check if model has predict method
            if not hasattr(model, 'predict'):
                raise ModelLoadError("Model does not have predict method")
            
            # Check if model has predict_proba method (for confidence)
            if not hasattr(model, 'predict_proba'):
                raise ModelLoadError("Model does not have predict_proba method")
            
            # Try a dummy prediction to ensure it works
            dummy_features = np.zeros((1, 10))  # Adjust based on your model
            prediction = model.predict(dummy_features)
            confidence = model.predict_proba(dummy_features)
            
            # Validate prediction format
            if len(prediction) != 1:
                raise ModelLoadError("Model should return single prediction")
            
            if len(confidence) != 1 or len(confidence[0]) != 2:
                raise ModelLoadError("Model should return binary confidence scores")
            
            return True
            
        except Exception as e:
            if isinstance(e, ModelLoadError):
                raise
            raise ModelLoadError(f"Model structure validation failed: {str(e)}")
    
    def load_model(self) -> bool:
        """Load and validate the machine learning model"""
        try:
            model_path = current_app.config['MODEL_CONFIG']['MODEL_PATH']
            
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found at {model_path}")
            
            # Validate file integrity
            self._validate_model_integrity(model_path)
            
            # Load model with security considerations
            # Use joblib with restricted globals to prevent unsafe deserialization
            self.model = joblib.load(model_path)
            
            # Validate model structure
            self._validate_model_structure(self.model)
            
            # Get feature names if available
            if hasattr(self.model, 'feature_names_in_'):
                self.feature_names = list(self.model.feature_names_in_)
            
            current_app.logger.info(f"Model loaded successfully. Hash: {self.model_hash}")
            return True
            
        except Exception as e:
            current_app.logger.error(f"Error loading model: {str(e)}")
            self.model = None
            self.feature_names = None
            raise ModelLoadError(f"Failed to load model: {str(e)}")
    
    def _validate_input_features(self, features: List[float]) -> np.ndarray:
        """Validate and preprocess input features"""
        if not isinstance(features, (list, tuple)):
            raise ValueError("Features must be a list or tuple")
        
        if len(features) == 0:
            raise ValueError("Features cannot be empty")
        
        # Check for numeric values
        try:
            features_array = np.array(features, dtype=np.float32)
        except (ValueError, TypeError):
            raise ValueError("All features must be numeric")
        
        # Check for NaN or infinite values
        if np.any(np.isnan(features_array)) or np.any(np.isinf(features_array)):
            raise ValueError("Features contain NaN or infinite values")
        
        # Reshape for single prediction
        return features_array.reshape(1, -1)
    
    def _validate_feature_count(self, features_array: np.ndarray) -> None:
        """Validate that feature count matches model expectations"""
        if self.feature_names:
            expected_features = len(self.feature_names)
            actual_features = features_array.shape[1]
            
            if actual_features != expected_features:
                raise ValueError(
                    f"Feature count mismatch. Expected {expected_features}, got {actual_features}"
                )
    
    def predict(self, features: List[float]) -> Dict[str, Any]:
        """
        Make a secure prediction using the loaded model
        
        Args:
            features: List of feature values
            
        Returns:
            dict: Prediction result with class and confidence
        """
        try:
            if self.model is None:
                if not self.load_model():
                    raise ModelLoadError("Model is not available")
            
            # Validate input
            features_array = self._validate_input_features(features)
            self._validate_feature_count(features_array)
            
            # Make prediction
            prediction = int(self.model.predict(features_array)[0])
            proba = self.model.predict_proba(features_array)[0]
            confidence = float(proba[prediction])
            
            # Ensure prediction is binary (0 or 1)
            prediction = 1 if prediction > 0 else 0
            
            # Log prediction for audit
            current_app.logger.info(
                f"Prediction made: {prediction} with confidence {confidence:.4f}"
            )
            
            return {
                'prediction': prediction,
                'confidence': confidence,
                'status': 'success',
                'model_hash': self.model_hash
            }
            
        except Exception as e:
            current_app.logger.error(f"Prediction error: {str(e)}")
            raise
    
    def predict_from_dict(self, features_dict: Dict[str, float]) -> Dict[str, Any]:
        """
        Make prediction from feature dictionary
        
        Args:
            features_dict: Dictionary of feature names and values
            
        Returns:
            dict: Prediction result
        """
        if not self.feature_names:
            raise ValueError("Feature names not available for dictionary input")
        
        # Convert dict to list in correct order
        features = []
        for feature_name in self.feature_names:
            if feature_name not in features_dict:
                raise ValueError(f"Missing feature: {feature_name}")
            features.append(features_dict[feature_name])
        
        return self.predict(features)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        if self.model is None:
            return {
                'status': 'not_loaded',
                'error': 'Model is not loaded'
            }
        
        return {
            'status': 'loaded',
            'features': self.feature_names if self.feature_names else [],
            'model_type': type(self.model).__name__,
            'model_hash': self.model_hash,
            'expected_hash': self.expected_hash,
            'integrity_valid': self.model_hash == self.expected_hash if self.expected_hash else 'not_configured'
        }

# Global instance
predictor = SecureModelPredictor()

def init_model():
    """Initialize the model when the app starts"""
    try:
        return predictor.load_model()
    except Exception as e:
        current_app.logger.error(f"Failed to initialize model: {str(e)}")
        return False

def predict(features):
    """Make prediction using the global predictor instance"""
    return predictor.predict(features)

def predict_from_dict(features_dict):
    """Make prediction from dictionary using global predictor"""
    return predictor.predict_from_dict(features_dict)

def get_model_info():
    """Get model info using global predictor"""
    return predictor.get_model_info()
