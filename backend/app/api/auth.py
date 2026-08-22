"""
Rutas de API de Autenticación y Perfil de Estudiante
"""

from flask import Blueprint, jsonify, g
from ..utils.firebase_auth import require_auth, get_user_api_keys, ALLOWED_DOMAIN
from ..utils.logger import get_logger

logger = get_logger('mirofish.api.auth')

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user_profile():
    """Obtener el perfil del usuario autenticado"""
    try:
        user = g.get('user', {})
        return jsonify({
            "success": True,
            "data": {
                "uid": user.get('uid'),
                "email": user.get('email'),
                "name": user.get('name'),
                "picture": user.get('picture'),
                "domain": ALLOWED_DOMAIN
            }
        })
    except Exception as e:
        logger.error("Error al obtener perfil: %s", e)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@auth_bp.route('/keys', methods=['GET'])
@require_auth
def get_my_api_keys():
    """Obtener las API Keys guardadas en Firestore para el estudiante autenticado"""
    try:
        user = g.get('user', {})
        uid = user.get('uid')
        keys = get_user_api_keys(uid)
        
        # Ocultar parcialmente la clave de LLM por seguridad si existe
        masked_llm_key = ""
        if keys.get('llm_api_key'):
            raw = keys.get('llm_api_key')
            masked_llm_key = raw[:5] + "..." + raw[-4:] if len(raw) > 10 else "***"

        return jsonify({
            "success": True,
            "data": {
                "has_llm_key": bool(keys.get('llm_api_key')),
                "has_zep_key": bool(keys.get('zep_api_key')),
                "llm_base_url": keys.get('llm_base_url', ''),
                "llm_model_name": keys.get('llm_model_name', ''),
                "masked_llm_key": masked_llm_key
            }
        })
    except Exception as e:
        logger.error("Error al obtener claves de API: %s", e)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@auth_bp.route('/validate-keys', methods=['POST'])
def validate_api_keys():
    """
    Validar activamente las credenciales del LLM y Zep enviadas por el usuario
    """
    from flask import request
    from ..utils.llm_client import LLMClient
    from zep_cloud.client import Zep
    
    data = request.get_json() or {}
    llm_api_key = data.get('llm_api_key')
    llm_base_url = data.get('llm_base_url') or 'https://api.openai.com/v1'
    llm_model_name = data.get('llm_model_name') or 'gpt-4o-mini'
    zep_api_key = data.get('zep_api_key')
    
    if not llm_api_key:
        return jsonify({
            "success": False,
            "llm_valid": False,
            "error": "Por favor ingresa la LLM API Key para validar."
        }), 400

    errors = []
    llm_valid = False
    zep_valid = False
    
    # 1. Probar conexión LLM
    try:
        llm = LLMClient(api_key=llm_api_key, base_url=llm_base_url, model=llm_model_name)
        response = llm.chat(
            messages=[{"role": "user", "content": "Responde OK"}],
            max_tokens=5
        )
        if response:
            llm_valid = True
    except Exception as e:
        err_msg = str(e)
        if "401" in err_msg or "invalid_api_key" in err_msg.lower() or "incorrect api key" in err_msg.lower():
            errors.append("Clave de LLM inválida (Error 401 Unauthorized).")
        elif "404" in err_msg or "model_not_found" in err_msg.lower():
            errors.append(f"El modelo '{llm_model_name}' no existe o no tienes acceso en esa API.")
        elif "connection" in err_msg.lower() or "base_url" in err_msg.lower():
            errors.append(f"No se pudo conectar a la Base URL '{llm_base_url}'. Revisa la URL.")
        else:
            errors.append(f"Error al conectar con LLM: {err_msg[:120]}")

    # 2. Probar Zep (opcional si se provee)
    if zep_api_key:
        try:
            client = Zep(api_key=zep_api_key)
            # Intentar list o get arbitrario
            client.graph.get(graph_id="non_existent_test_id_mirofish")
            zep_valid = True
        except Exception as e:
            err_msg = str(e)
            if "404" in err_msg or "not found" in err_msg.lower():
                # Un 404 de Zep indica que la API Key es válida (reconoció el token pero el grafo test no existe)
                zep_valid = True
            elif "401" in err_msg or "unauthorized" in err_msg.lower():
                errors.append("Clave de Zep API Key inválida (401 Unauthorized).")
            else:
                zep_valid = True  # Asumir válido si no es error de credencial

    if errors:
        return jsonify({
            "success": False,
            "llm_valid": llm_valid,
            "zep_valid": zep_valid,
            "error": " ".join(errors)
        }), 400

    return jsonify({
        "success": True,
        "llm_valid": True,
        "zep_valid": zep_valid,
        "message": "✓ Conexión exitosa con el modelo LLM y servicios."
    })
