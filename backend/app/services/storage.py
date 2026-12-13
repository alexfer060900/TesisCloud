import boto3
import logging
from botocore.config import Config
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


def get_s3_client():
    """Crear cliente S3 configurado para MinIO (local) o AWS S3 (producción)."""
    try:
        client_kwargs = {
            'region_name': settings.AWS_S3_REGION,
            'config': Config(
                retries={
                    'max_attempts': 10,
                    'mode': 'standard'
                }
            ),
        }

        # Si está configurado MINIO_ENDPOINT, usamos MinIO local (desarrollo)
        if settings.MINIO_ENDPOINT:
            client_kwargs['endpoint_url'] = f"http://{settings.MINIO_ENDPOINT}"
            client_kwargs['aws_access_key_id'] = settings.MINIO_ACCESS_KEY
            client_kwargs['aws_secret_access_key'] = settings.MINIO_SECRET_KEY
        else:
            # En producción usamos AWS S3 directo con las credenciales de AWS
            client_kwargs['aws_access_key_id'] = settings.AWS_ACCESS_KEY_ID
            client_kwargs['aws_secret_access_key'] = settings.AWS_SECRET_ACCESS_KEY

        client = boto3.client('s3', **client_kwargs)
        return client
    except Exception as e:
        logger.error(f"[STORAGE] Error creando cliente S3: {e}")
        raise


def get_bucket_name() -> str:
    """Obtener nombre del bucket de audios."""
    return settings.AWS_S3_BUCKET


def ensure_bucket_exists():
    """Crear el bucket si no existe (solo en desarrollo/local)."""
    import os
    # En producción con Docker, el bucket se crea manualmente o al primer upload
    # Esta función está pensada para development con MinIO local
    if os.getenv("ENVIRONMENT") == "development":
        try:
            client = get_s3_client()
            client.head_bucket(Bucket=get_bucket_name())
            logger.info(f"[STORAGE] Bucket {get_bucket_name()} ya existe o es accesible")
        except Exception:
            try:
                client = get_s3_client()
                client.create_bucket(Bucket=get_bucket_name())
                logger.info(f"[STORAGE] Bucket {get_bucket_name()} creado exitosamente")
            except Exception as e:
                logger.warning(f"[STORAGE] No se pudo crear bucket (puede que ya exista): {e}")