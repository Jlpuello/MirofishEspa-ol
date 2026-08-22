"""
Módulo de Autenticación Firebase Admin
Verificación de tokens JWT de Firebase y restricción de dominio institucional (@unitecnar.edu.co)
"""

import os
import functools
import logging
from flask import request, jsonify, g

import firebase_admin
from firebase_admin import credentials, auth, firestore

logger = logging.getLogger('mirofish.auth')

ALLOWED_DOMAIN = "@unitecnar.edu.co"

# Inicializar Firebase Admin SDK si no se ha inicializado
def _init_firebase():
    if not firebase_admin._apps:
        # Intentar cargar credenciales desde archivo de servicio si existe, o inicialización predeterminada de proyecto
        cred_path = os.environ.get('FIREBASE_CREDENTIALS_PATH') or os.path.join(
            os.path.dirname(__file__), '../../../serviceAccountKey.json'
        )
        
        project_id = os.environ.get('FIREBASE_PROJECT_ID', 'mirofishunitecnar')
        
        if os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred, {'projectId': project_id})
            logger.info("Firebase Admin inicializado con serviceAccountKey.json")
        else:
            # Inicializar con project_id para entornos con credenciales de aplicación por defecto (GCP)
            firebase_admin.initialize_app(options={'projectId': project_id})
            logger.info("Firebase Admin inicializado con projectId: %s", project_id)

try:
    _init_firebase()
except Exception as e:
    logger.warning("Precaución al inicializar Firebase Admin: %s", e)


def get_firestore_client():
    """Obtener cliente de Firestore"""
    return firestore.client()


def verify_institutional_email(email: str) -> bool:
    """Verificar si el correo pertenece al dominio de la universidad"""
    if not email:
        return False
    return email.lower().endswith(ALLOWED_DOMAIN.lower())


def require_auth(f):
    """
    Decorador Flask para proteger endpoints y validar token de Firebase
    Garantiza que el token sea válido y pertenezca al dominio @unitecnar.edu.co
    """
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                "success": False,
                "error": "Acceso no autorizado: Se requiere token de autorización"
            }), 401
        
        id_token = auth_header.split('Bearer ')[1].strip()
        
        try:
            decoded_token = None
            
            # Intentar verificación con Firebase Admin
            try:
                decoded_token = auth.verify_id_token(id_token)
            except Exception as admin_err:
                logger.debug("Verificación Firebase Admin no disponible (%s), usando certificados públicos de Google...", admin_err)
                # Fallback: Verificación directa usando los certificados públicos x509 de Google (sin requerir ADC ni serviceAccountKey)
                from google.oauth2 import id_token as google_id_token
                from google.auth.transport import requests as google_requests
                
                req = google_requests.Request()
                project_id = os.environ.get('FIREBASE_PROJECT_ID', 'mirofishunitecnar')
                decoded_token = google_id_token.verify_firebase_token(id_token, req, audience=project_id)
            
            if not decoded_token:
                raise ValueError("No se pudo decodificar el token de Firebase")
            
            uid = decoded_token.get('uid') or decoded_token.get('user_id')
            email = decoded_token.get('email', '')
            name = decoded_token.get('name', email.split('@')[0] if email else 'Estudiante')
            
            # Restricción de Dominio Institucional
            if not verify_institutional_email(email):
                logger.warning("Intento de acceso denegado para correo no institucional: %s", email)
                return jsonify({
                    "success": False,
                    "error": f"Acceso restringido: Solo se permiten correos del dominio {ALLOWED_DOMAIN}"
                }), 403
            
            # Guardar información del usuario en el contexto 'g' de Flask
            g.user = {
                "uid": uid,
                "email": email,
                "name": name,
                "picture": decoded_token.get('picture', '')
            }
            g.id_token = id_token
            
            return f(*args, **kwargs)
            
        except Exception as e:
            logger.error("Error en verificación de token Firebase: %s", e)
            return jsonify({
                "success": False,
                "error": f"Error de autenticación: {str(e)}"
            }), 401

    return decorated_function


def _fetch_firestore_via_rest(uid: str, id_token: str = None) -> dict:
    """Fallback para leer de Firestore vía REST API usando el idToken del usuario"""
    import requests
    project_id = os.environ.get('FIREBASE_PROJECT_ID', 'mirofishunitecnar')
    url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/users/{uid}/settings/apikeys"
    
    headers = {}
    if id_token:
        headers["Authorization"] = f"Bearer {id_token}"
    
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            fields = resp.json().get('fields', {})
            result = {}
            for k, v in fields.items():
                if 'stringValue' in v:
                    result[k] = v['stringValue']
            return result
    except Exception as e:
        logger.debug("Falló lectura REST de Firestore para uid %s: %s", uid, e)
    
    return {}


def get_user_api_keys(uid: str) -> dict:
    """
    Recuperar de Firestore las API Keys guardadas tal cual por el estudiante bajo /users/{uid}/settings/apikeys.
    Si una clave no está configurada por el estudiante o Firestore Admin SDK falla, usa la REST API o cae en las de Config.
    """
    from ..config import Config
    
    keys = {
        "llm_api_key": Config.LLM_API_KEY,
        "llm_base_url": Config.LLM_BASE_URL,
        "llm_model_name": Config.LLM_MODEL_NAME,
        "zep_api_key": Config.ZEP_API_KEY
    }
    
    if not uid:
        return keys
    
    # 0. Intentar recuperación desde Caché Redis (TTL 15 min)
    from .redis_client import redis_client
    cache_key = f"user:keys:{uid}"
    cached_keys = redis_client.get_json(cache_key)
    if cached_keys:
        return cached_keys
    
    user_data = {}
    
    # 1. Intentar lectura mediante SDK Admin
    try:
        db = get_firestore_client()
        doc_ref = db.collection('users').document(uid).collection('settings').document('apikeys')
        doc = doc_ref.get()
        if doc.exists:
            user_data = doc.to_dict() or {}
    except Exception as e:
        logger.debug("SDK Admin Firestore no disponible para uid %s. Intentando vía REST API...", uid)
        # 2. Fallback: lectura mediante Firestore REST API con el idToken del usuario
        id_token = g.get('id_token') if g else None
        user_data = _fetch_firestore_via_rest(uid, id_token=id_token)
    
    if user_data.get('llm_api_key'):
        keys['llm_api_key'] = user_data.get('llm_api_key')
    if user_data.get('llm_base_url'):
        keys['llm_base_url'] = user_data.get('llm_base_url')
    if user_data.get('llm_model_name'):
        keys['llm_model_name'] = user_data.get('llm_model_name')
    if user_data.get('zep_api_key'):
        keys['zep_api_key'] = user_data.get('zep_api_key')
    
    # Guardar en Redis por 15 minutos
    redis_client.set_json(cache_key, keys, ttl_seconds=900)
    
    return keys


def get_llm_client_for_user(uid: str):
    """Crear instancia de LLMClient con las credenciales del usuario"""
    from .llm_client import LLMClient
    keys = get_user_api_keys(uid)
    return LLMClient(
        api_key=keys.get('llm_api_key'),
        base_url=keys.get('llm_base_url'),
        model=keys.get('llm_model_name')
    )


def get_graph_builder_for_user(uid: str):
    """Crear instancia de GraphBuilderService con las credenciales de Zep del usuario"""
    from ..services.graph_builder import GraphBuilderService
    keys = get_user_api_keys(uid)
    return GraphBuilderService(
        api_key=keys.get('zep_api_key')
    )

