"""The job database never holds repository credentials: a job's stored
configuration is the sanitized form.  The builder adds the server's own
repository users when it starts the job."""
import sqlite3

import pytest

from conary import versions
from conary.deps import deps

from rmake.build import buildcfg
from rmake.build import builder
from rmake.build import buildjob
from rmake.build import buildtrove
from rmake.server import servercfg

SECRET = 'hunter2-not-a-real-password'


def _job():
    cfg = buildcfg.BuildConfiguration(False, ignoreErrors=True)
    cfg.user.addServerGlob('localhost', 'admin', SECRET)
    cfg.entitlement.addEntitlement('localhost', 'ENTITLEMENT-' + SECRET)
    cfg.rmakeUser = ('rmake', SECRET)
    cfg.repositoryMap['localhost'] = 'https://example.invalid/conary/'
    job = buildjob.BuildJob(uuid='uuid-1', owner='me')
    trv = buildtrove.BuildTrove(
        None, 'hello:source',
        versions.ThawVersion('/localhost@rmake:e2e/1234567890.000:1.0-1'),
        deps.parseFlavor('is: x86'))
    job.addBuildTrove(trv)
    job.setMainConfig(cfg)
    return job


def _stored(db):
    """A job with credentials, added to db; the job and its stored form."""
    job = _job()
    db.addJob(job)
    db.commit()
    return job, db.getJob(job.jobId, withConfigs=True)


def test_stored_config_has_no_credentials(jobDb):
    db = jobDb
    job, got = _stored(db)
    cfg = got.getMainConfig()
    assert list(cfg.user) == []
    assert list(cfg.entitlement) == []
    # everything else survives
    assert cfg.repositoryMap['localhost'] == 'https://example.invalid/conary/'
    assert list(db.getJobConfig(job.jobId).user) == []
    assert list(db.getConfig(job.jobId, '').user) == []
    # the caller's own object is left alone
    assert list(job.getMainConfig().user)


def test_raw_database_has_no_password(jobDb, tmp_path):
    _stored(jobDb)
    jobDb.close()
    path = str(tmp_path / 'rmake.db')
    con = sqlite3.connect(path)
    dump = '\n'.join(con.iterdump())
    con.close()
    assert SECRET not in dump
    with open(path, 'rb') as f:
        assert SECRET.encode() not in f.read()


def test_restart_job_keeps_working_without_credentials(jobDb, tmp_path):
    db = jobDb
    _, got = _stored(db)
    path = str(tmp_path / 'job.bz2')
    got.writeToFile(path)
    loaded = buildjob.BuildJob.loadFromFile(path)
    assert list(loaded.getMainConfig().user) == []
    db.addJob(loaded)
    db.commit()
    assert db.getJob(loaded.jobId, withConfigs=True).getMainConfig() \
        .repositoryMap['localhost'] == 'https://example.invalid/conary/'


class _StopAfterConfigs(Exception):
    pass


class _Worker:
    # initializeBuild hands the troves to the worker once the configs are
    # set up; stopping there leaves just the part under test
    def loadTroves(self, *args):
        raise _StopAfterConfigs


def test_builder_adds_the_server_users(jobDb):
    scfg = servercfg.rMakeConfiguration(False)
    scfg.reposUser.addServerGlob('localhost', 'admin', SECRET)
    _, got = _stored(jobDb)
    assert list(got.getMainConfig().user) == []

    # Builder.__init__ opens the build log and a repository client; the
    # seam is initializeBuild on a builder holding only what it reads
    bld = object.__new__(builder.Builder)
    bld.serverCfg = scfg
    bld.job = got
    bld.worker = _Worker()
    bld.eventHandler = None
    with pytest.raises(_StopAfterConfigs):
        bld.initializeBuild()
    for buildCfg in got.iterConfigList():
        assert ('localhost', 'admin', SECRET) in list(buildCfg.user)
