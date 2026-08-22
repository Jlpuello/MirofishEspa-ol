"""
Punto de entrada para la ejecución del backend de MiroFish
"""

import os
import sys

# Resolver el problema de codificación de caracteres en la consola de Windows: configurar UTF-8 antes de cualquier importación
if sys.platform == 'win32':
    # Configurar variable de entorno para asegurar que Python utilice UTF-8
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    # Reconfigurar los flujos de salida estándar a UTF-8
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Agregar la raíz del proyecto al sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.config import Config


def main():
    """Función principal"""
    # Validar configuración
    errors = Config.validate()
    if errors:
        print("Error de configuración:")
        for err in errors:
            print(f"  - {err}")
        print("\nPor favor revisa la configuración en el archivo .env")
        sys.exit(1)
    
    # Crear la aplicación Flask
    app = create_app()
    
    # Obtener configuración de ejecución
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', 5000))
    debug = Config.DEBUG
    
    # Iniciar el servicio
    app.run(host=host, port=port, debug=debug, threaded=True)


if __name__ == '__main__':
    # Ejecutar servidor Flask en el puerto 5000
    main()


