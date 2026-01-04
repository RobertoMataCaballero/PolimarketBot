#!/usr/bin/env python3
"""
Script de inicio para el bot de Polymarket.
Carga automáticamente las variables de entorno desde .env
"""
import os
import sys
from pathlib import Path

def load_env_file():
    """Carga las variables de entorno desde el archivo .env"""
    env_file = Path(__file__).parent / '.env'
    
    if not env_file.exists():
        print("❌ Archivo .env no encontrado")
        print("Crea un archivo .env con:")
        print("PolyAddress=tu_direccion")
        print("PolyKey=tu_clave_privada")
        return False
    
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip()
    
    return True

def start_bot():
    """Inicia el bot de Polymarket"""
    print("🚀 Iniciando Polymarket Bot...")
    print("=" * 50)
    
    # Cargar variables de entorno
    if not load_env_file():
        return
    
    # Verificar credenciales
    from test_credentials import test_credentials
    if not test_credentials():
        print("❌ Error en las credenciales. Bot detenido.")
        return
    
    print("=" * 50)
    print("✅ Iniciando operaciones automáticas...")
    print("Presiona Ctrl+C para detener el bot")
    print("=" * 50)
    
    # Importar y ejecutar el bot principal
    from main import startup
    startup()

if __name__ == "__main__":
    try:
        start_bot()
    except KeyboardInterrupt:
        print("\n🛑 Bot detenido por el usuario")
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        sys.exit(1)
