from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GOVERNANCE_",
        env_file=".env",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+asyncpg://governance:governance@localhost:5432/governance"

    # JWT
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Keycloak (identity)
    keycloak_url: str = "http://localhost:8080"
    keycloak_realm: str = "governance"
    keycloak_client_id: str = "governance-api"
    keycloak_client_secret: str = ""

    # OpenFGA (authorization)
    openfga_url: str = "http://localhost:8081"
    openfga_store_id: str = ""

    # OPA (policy engine)
    opa_url: str = "http://localhost:8181"

    # Temporal (workflow engine)
    temporal_host: str = "localhost:7233"
    temporal_namespace: str = "governance"

    # OTEL
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "governance-api"

    # App bootstrap admin (used if Keycloak is not configured)
    bootstrap_admin_username: str = "admin"
    bootstrap_admin_password: str = "admin"

    # Disable JWT enforcement — set True in dev/test environments
    auth_disabled: bool = False


settings = Settings()
