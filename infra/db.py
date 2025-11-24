from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# -------------------------
# Configurações do banco (teste local)
# -------------------------
DB_HOST = "solidario-aurora-postgres.cluster-czcy002oql80.sa-east-1.rds.amazonaws.com"
DB_NAME = "solidariodb"
DB_USER = ""
DB_PASSWORD = ""
DB_PORT = 5432

# String de conexão SQLAlchemy
DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Engine e sessão
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
