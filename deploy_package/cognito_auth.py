import boto3
import jwt
import requests
import json
import logging
import hashlib
import hmac
import base64
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, session, redirect, url_for
from botocore.exceptions import ClientError
import os
from decouple import config

class CognitoAuth:
    def __init__(self):
        # Cấu hình Cognito từ environment variables
        self.user_pool_id = config('COGNITO_USER_POOL_ID', default='')
        self.client_id = config('COGNITO_CLIENT_ID', default='')
        self.client_secret = config('COGNITO_CLIENT_SECRET', default='')
        self.region = config('AWS_REGION', default='ap-southeast-1')
        self.domain = config('COGNITO_DOMAIN', default='')
        
        # Khởi tạo Cognito client
        self.cognito_client = boto3.client('cognito-idp', region_name=self.region)
        
        # URL endpoints
        self.auth_endpoint = f"https://{self.domain}.auth.{self.region}.amazoncognito.com"
        self.token_endpoint = f"{self.auth_endpoint}/oauth2/token"
        self.userinfo_endpoint = f"{self.auth_endpoint}/oauth2/userInfo"
        
        # JWT keys cache
        self.jwt_keys = None
        self.jwt_keys_expiry = None
        
        logging.info(f"✅ Cognito Auth initialized - User Pool: {self.user_pool_id}, Client: {self.client_id}")
    
    def calculate_secret_hash(self, username):
        """Tính toán SECRET_HASH cho client secret"""
        if not self.client_secret:
            return None
        
        message = username + self.client_id
        dig = hmac.new(str(self.client_secret).encode('utf-8'), 
                      msg=str(message).encode('utf-8'), 
                      digestmod=hashlib.sha256).digest()
        return base64.b64encode(dig).decode()
    
    def get_jwt_keys(self):
        """Lấy public keys để verify JWT tokens"""
        try:
            # Cache keys trong 1 giờ
            if self.jwt_keys and self.jwt_keys_expiry and datetime.now() < self.jwt_keys_expiry:
                return self.jwt_keys
            
            keys_url = f"https://cognito-idp.{self.region}.amazonaws.com/{self.user_pool_id}/.well-known/jwks.json"
            response = requests.get(keys_url)
            response.raise_for_status()
            
            self.jwt_keys = response.json()['keys']
            self.jwt_keys_expiry = datetime.now() + timedelta(hours=1)
            
            logging.info(f"✅ JWT keys cached successfully")
            return self.jwt_keys
            
        except Exception as e:
            logging.error(f"❌ Error fetching JWT keys: {e}")
            return None
    
    def verify_token(self, token):
        """Xác thực JWT token"""
        try:
            # Decode token header để lấy kid
            header = jwt.get_unverified_header(token)
            kid = header.get('kid')
            
            if not kid:
                logging.error("❌ No 'kid' in token header")
                return None
            
            # Tìm public key tương ứng
            keys = self.get_jwt_keys()
            if not keys:
                return None
            
            public_key = None
            for key in keys:
                if key['kid'] == kid:
                    public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
                    break
            
            if not public_key:
                logging.error(f"❌ No matching key found for kid: {kid}")
                return None
            
            # Verify token
            payload = jwt.decode(
                token,
                public_key,
                algorithms=['RS256'],
                audience=self.client_id,
                issuer=f"https://cognito-idp.{self.region}.amazonaws.com/{self.user_pool_id}"
            )
            
            logging.info(f"✅ Token verified for user: {payload.get('cognito:username', 'unknown')}")
            return payload
            
        except jwt.ExpiredSignatureError:
            logging.warning("⚠️ Token expired")
            return None
        except jwt.InvalidTokenError as e:
            logging.error(f"❌ Invalid token: {e}")
            return None
        except Exception as e:
            logging.error(f"❌ Error verifying token: {e}")
            return None
    
    def login(self, username, password):
        """Đăng nhập với username/password"""
        try:
            # Tính toán SECRET_HASH nếu có client secret
            secret_hash = self.calculate_secret_hash(username)
            
            # Chuẩn bị AuthParameters
            auth_params = {
                'USERNAME': username,
                'PASSWORD': password
            }
            
            # Thêm SECRET_HASH nếu có
            if secret_hash:
                auth_params['SECRET_HASH'] = secret_hash
            
            response = self.cognito_client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow='USER_PASSWORD_AUTH',
                AuthParameters=auth_params
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                auth_result = response['AuthenticationResult']
                logging.info(f"✅ Login successful for user: {username}")
                return {
                    'success': True,
                    'access_token': auth_result['AccessToken'],
                    'id_token': auth_result['IdToken'],
                    'refresh_token': auth_result.get('RefreshToken'),
                    'expires_in': auth_result['ExpiresIn']
                }
            else:
                logging.error(f"❌ Login failed for user: {username}")
                return {'success': False, 'error': 'Authentication failed'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Cognito login error: {error_code} - {error_message}")
            
            if error_code == 'NotAuthorizedException':
                return {'success': False, 'error': 'Sai tên đăng nhập hoặc mật khẩu'}
            elif error_code == 'UserNotConfirmedException':
                return {'success': False, 'error': 'Tài khoản chưa được xác nhận'}
            elif error_code == 'UserNotFoundException':
                return {'success': False, 'error': 'Tài khoản không tồn tại'}
            else:
                return {'success': False, 'error': f'Lỗi đăng nhập: {error_message}'}
        
        except Exception as e:
            logging.error(f"❌ Unexpected login error: {e}")
            return {'success': False, 'error': 'Lỗi hệ thống'}
    
    def register(self, username, email, password, attributes=None):
        """Đăng ký tài khoản mới"""
        try:
            user_attributes = [
                {
                    'Name': 'email',
                    'Value': email
                }
            ]
            
            # Thêm custom attributes nếu có
            if attributes:
                for key, value in attributes.items():
                    user_attributes.append({
                        'Name': key,
                        'Value': str(value)
                    })
            
            response = self.cognito_client.sign_up(
                ClientId=self.client_id,
                Username=username,
                Password=password,
                UserAttributes=user_attributes
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info(f"✅ Registration successful for user: {username}")
                return {
                    'success': True,
                    'user_sub': response['UserSub'],
                    'message': 'Đăng ký thành công. Vui lòng kiểm tra email để xác nhận tài khoản.'
                }
            else:
                return {'success': False, 'error': 'Đăng ký thất bại'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Cognito registration error: {error_code} - {error_message}")
            
            if error_code == 'UsernameExistsException':
                return {'success': False, 'error': 'Tên đăng nhập đã tồn tại'}
            elif error_code == 'InvalidPasswordException':
                return {'success': False, 'error': 'Mật khẩu không đủ mạnh'}
            elif error_code == 'InvalidParameterException':
                return {'success': False, 'error': 'Thông tin không hợp lệ'}
            else:
                return {'success': False, 'error': f'Lỗi đăng ký: {error_message}'}
        
        except Exception as e:
            logging.error(f"❌ Unexpected registration error: {e}")
            return {'success': False, 'error': 'Lỗi hệ thống'}
    
    def confirm_registration(self, username, confirmation_code):
        """Xác nhận đăng ký"""
        try:
            response = self.cognito_client.confirm_sign_up(
                ClientId=self.client_id,
                Username=username,
                ConfirmationCode=confirmation_code
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info(f"✅ Registration confirmed for user: {username}")
                return {'success': True, 'message': 'Xác nhận thành công'}
            else:
                return {'success': False, 'error': 'Xác nhận thất bại'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Confirmation error: {error_code} - {error_message}")
            
            if error_code == 'CodeMismatchException':
                return {'success': False, 'error': 'Mã xác nhận không đúng'}
            elif error_code == 'ExpiredCodeException':
                return {'success': False, 'error': 'Mã xác nhận đã hết hạn'}
            else:
                return {'success': False, 'error': f'Lỗi xác nhận: {error_message}'}
    
    def forgot_password(self, username):
        """Gửi mã reset password"""
        try:
            response = self.cognito_client.forgot_password(
                ClientId=self.client_id,
                Username=username
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info(f"✅ Password reset code sent to user: {username}")
                return {'success': True, 'message': 'Mã reset password đã được gửi qua email'}
            else:
                return {'success': False, 'error': 'Gửi mã reset thất bại'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Forgot password error: {error_code} - {error_message}")
            
            if error_code == 'UserNotFoundException':
                return {'success': False, 'error': 'Tài khoản không tồn tại'}
            else:
                return {'success': False, 'error': f'Lỗi: {error_message}'}
    
    def confirm_forgot_password(self, username, confirmation_code, new_password):
        """Xác nhận reset password"""
        try:
            response = self.cognito_client.confirm_forgot_password(
                ClientId=self.client_id,
                Username=username,
                ConfirmationCode=confirmation_code,
                Password=new_password
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info(f"✅ Password reset successful for user: {username}")
                return {'success': True, 'message': 'Đặt lại mật khẩu thành công'}
            else:
                return {'success': False, 'error': 'Đặt lại mật khẩu thất bại'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Confirm forgot password error: {error_code} - {error_message}")
            
            if error_code == 'CodeMismatchException':
                return {'success': False, 'error': 'Mã xác nhận không đúng'}
            elif error_code == 'ExpiredCodeException':
                return {'success': False, 'error': 'Mã xác nhận đã hết hạn'}
            elif error_code == 'InvalidPasswordException':
                return {'success': False, 'error': 'Mật khẩu mới không đủ mạnh'}
            else:
                return {'success': False, 'error': f'Lỗi: {error_message}'}
    
    def refresh_token(self, refresh_token):
        """Làm mới access token"""
        try:
            response = self.cognito_client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow='REFRESH_TOKEN_AUTH',
                AuthParameters={
                    'REFRESH_TOKEN': refresh_token
                }
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                auth_result = response['AuthenticationResult']
                logging.info("✅ Token refreshed successfully")
                return {
                    'success': True,
                    'access_token': auth_result['AccessToken'],
                    'id_token': auth_result['IdToken'],
                    'expires_in': auth_result['ExpiresIn']
                }
            else:
                return {'success': False, 'error': 'Refresh token failed'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Refresh token error: {error_code} - {error_message}")
            return {'success': False, 'error': f'Lỗi refresh token: {error_message}'}
    
    def logout(self, access_token):
        """Đăng xuất"""
        try:
            response = self.cognito_client.global_sign_out(
                AccessToken=access_token
            )
            
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info("✅ Logout successful")
                return {'success': True, 'message': 'Đăng xuất thành công'}
            else:
                return {'success': False, 'error': 'Đăng xuất thất bại'}
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logging.error(f"❌ Logout error: {error_code} - {error_message}")
            return {'success': False, 'error': f'Lỗi đăng xuất: {error_message}'}

# Khởi tạo instance
cognito_auth = CognitoAuth()

# Decorator để bảo vệ routes
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Kiểm tra session
        if 'user' in session:
            return f(*args, **kwargs)
        
        # Kiểm tra Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            payload = cognito_auth.verify_token(token)
            if payload:
                # Lưu thông tin user vào session
                session['user'] = {
                    'username': payload.get('cognito:username'),
                    'email': payload.get('email'),
                    'sub': payload.get('sub')
                }
                return f(*args, **kwargs)
        
        # Không có xác thực hợp lệ
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Unauthorized', 'message': 'Vui lòng đăng nhập'}), 401
        else:
            return redirect(url_for('login'))
    
    return decorated_function

# Decorator để kiểm tra quyền admin
def require_admin(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            else:
                return redirect(url_for('login'))
        
        # Kiểm tra quyền admin (có thể customize theo nhu cầu)
        user = session['user']
        if not user.get('is_admin', False):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Forbidden', 'message': 'Không có quyền truy cập'}), 403
            else:
                return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    
    return decorated_function 