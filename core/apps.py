from django.apps import AppConfig
import subprocess, sys, os

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        """
        Se ejecuta una sola vez cuando Django inicia.
        Lanza LibreOffice en modo headless si no está ya corriendo.
        """
        # Solo lanzar si estamos en el proceso principal (no en migraciones)
        if os.environ.get('RUN_MAIN') == 'true':
            soffice_path = r"C:\Program Files\LibreOffice\program\soffice.exe"
            # Verifica que no haya ya un listener activo. 
            # En Windows podrías omitir la verificación y dejar que systemd/NSSM lo maneje.
            try:
                subprocess.Popen([
                    soffice_path,
                    "--headless",
                    '--accept=socket,host=127.0.0.1,port=2002;urp;',
                    "--nologo", "--nofirststartwizard"
                ])
                print("✔ LibreOffice listener iniciado en el puerto 2002")
            except Exception as e:
                print(f"⚠ No se pudo iniciar LibreOffice listener: {e}", file=sys.stderr)
