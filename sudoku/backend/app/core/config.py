"""Application settings."""


class Settings:
    APP_NAME: str = "Sudoku CSP Solver"
    CORS_ORIGINS: list[str] = ["http://localhost:4200"]  # Angular dev server


settings = Settings()
