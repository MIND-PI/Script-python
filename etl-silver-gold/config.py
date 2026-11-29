import boto3, os, pandas as pd
from botocore.exceptions import ClientError
import mysql.connector

def configure_env():
    try:
        import dotenv
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        dotenv.load_dotenv(os.path.join(BASE_DIR, ".env"))
    except ImportError:
        pass


def conn_s3():
    return boto3.client("s3", region_name=os.getenv('AWS_BUCKET_REGION'))

def conn_mysql():
    mydb = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        port=int(os.getenv("DB_PORT", 3306))
    )
    return mydb


def carregar_clps_inativos():
    """Ids dos CLPs com clp.status = 0. Macro e Micro de modelo precisam descartar os mesmos CLPs."""
    conexao = conn_mysql()
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT idClp, status FROM clp")
        inativos = {int(i) for i, s in cursor.fetchall() if s is not None and int(s) == 0}
        cursor.close()
    finally:
        conexao.close()
    return inativos


LIMITE_ESTAVEL = 75
LIMITE_ATENCAO = 50

def classificar_health(score):
    if pd.isna(score):
        return "Sem dados"
    if score >= LIMITE_ESTAVEL:
        return "Estável"
    if score >= LIMITE_ATENCAO:
        return "Atenção"
    return "Crítico"


def resumo_health_modelo(healths):
    """
    Health do MODELO: média do health médio de cada CLP (uma linha por CLP) e o status dela.
    É a regra do ranking da tela Macro. A Micro usa esta mesma função para o status do
    cabeçalho, para as duas telas nunca divergirem (antes a Micro usava a mediana).
    """
    serie = pd.to_numeric(pd.Series(healths), errors="coerce").dropna()
    valor = None if serie.empty else float(serie.mean())
    return {"unidades": int(len(serie)), "health_medio": valor, "status": classificar_health(valor)}
