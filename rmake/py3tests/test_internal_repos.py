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


def test_setup_repos_user_creates_password_once(tmp_path):
    from rmake.server import repos, servercfg
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path)
    cfg.reposName = 'rmake-e2e'
    repos.setupReposUser(cfg)
    ((name, user, password),) = list(cfg.reposUser)
    assert (name, user) == ('rmake-e2e', 'rmake')
    assert len(password) == 16
    pwFile = tmp_path / 'repos' / 'password'
    assert pwFile.read_text() == password + '\n'
    assert (pwFile.stat().st_mode & 0o777) == 0o600
    # a second server process reads the same password, a configured user stays
    cfg2 = servercfg.rMakeConfiguration(False)
    cfg2.serverDir = str(tmp_path)
    cfg2.reposName = 'rmake-e2e'
    repos.setupReposUser(cfg2)
    assert list(cfg2.reposUser) == list(cfg.reposUser)
    repos.setupReposUser(cfg2)
    assert len(list(cfg2.reposUser)) == 1


def test_setup_repos_user_makes_repos_dir_even_with_a_user(tmp_path):
    # the repository database lives below <serverDir>/repos
    from rmake.server import repos, servercfg
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path / 'srv')
    cfg.reposUser.addServerGlob(cfg.reposName, 'x', 'y')
    repos.setupReposUser(cfg)
    assert (tmp_path / 'srv' / 'repos').is_dir()
    assert len(list(cfg.reposUser)) == 1


def test_upstream_user_does_not_replace_the_internal_one(tmp_path):
    # reposUser also carries the credentials for an upstream repository
    # (the hosted mode of the end-to-end test); the internal repository still
    # needs its own account
    from rmake.server import repos, servercfg
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path)
    cfg.reposName = 'rmake-e2e'
    cfg.reposUser.addServerGlob('upstream.example', 'admin', 'upw')
    repos.setupReposUser(cfg)
    assert cfg.reposUser.find('upstream.example') == ('admin', 'upw')
    user, password = cfg.reposUser.find('rmake-e2e')
    assert user == 'rmake' and len(password) == 16
    repos.setupReposUser(cfg)
    assert len(list(cfg.reposUser)) == 2
