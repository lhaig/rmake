"""rMake's internal repository config is built through the Conary parser."""
from rmake import compat
from rmake.server import repos
from rmake.server import servercfg
from conary import dbstore


def _cfg(tmp_path):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path)
    cfg.reposName = 'localhost'
    (tmp_path / 'repos').mkdir()
    return cfg


def test_contents_dir_is_a_content_store(tmp_path):
    cfg = _cfg(tmp_path)
    serverCfg = repos.makeRepositoryConfig(cfg)
    assert serverCfg.contentsDir == ('legacy', [cfg.getContentsPath()])


def test_add_user_to_fresh_repository(tmp_path):
    cfg = _cfg(tmp_path)
    serverCfg = repos.makeRepositoryConfig(cfg)
    driver, database = serverCfg.repositoryDB
    db = dbstore.connect(database, driver)
    compat.ConaryVersion().loadServerSchema(db)
    db.commit()
    db.close()
    repos.addUser(serverCfg, 'rmake', 'secret', write=True)
    # a second call takes the password-change path
    repos.addUser(serverCfg, 'rmake', 'other', write=True)
