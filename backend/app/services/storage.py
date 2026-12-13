import boto3
import logging
from botocore.config import Config
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


def get_s3_client():
    """Crear cliente S3 configurado para MinIO (S3-compatible)."""
    try:
        client = boto3.client(
            's3',
            endpoint_url=f"http://{settings.MINIO_ENDPOINT}",
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            region_name=settings.AWS_S3_REGION,
            config=Config(
                retries={
                    'max_attempts': 10,
                    'mode': 'standard'
                }
            ),
        )
        # Verificar conexión haciendo una lista de buckets simplificada
        # Notar: MinIO no soporta ListBuckets de la misma manera, probamos head bucket
        return client
    except Exception as e:
        logger.error(f"[STORAGE] Error creando cliente MinIO: {e}")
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