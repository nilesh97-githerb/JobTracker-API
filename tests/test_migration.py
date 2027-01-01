from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, create_engine


def test_migration_upgrade_and_downgrade(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setenv('DATABASE_URL', url)
    config = Config('alembic.ini')
    command.upgrade(config, 'head')
    engine = create_engine(url)
    inspector = inspect(engine)
    assert 'applications' in inspector.get_table_names()
    assert {'ix_app_status_archived','ix_app_followup'} <= {i['name'] for i in inspector.get_indexes('applications')}
    command.downgrade(config, 'base')
    assert 'applications' not in inspect(engine).get_table_names()
    engine.dispose()
