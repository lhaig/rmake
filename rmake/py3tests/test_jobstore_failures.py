"""Failure reasons with NUL and control characters round-trip the job store."""
from conary import versions
from conary.deps import deps

from rmake import failure
from rmake.build import buildjob
from rmake.build import buildtrove
from rmake.db import database

NASTY = 'tb\x00 x\x1b[0m'


def _open(tmp_path):
    db = database.Database(('sqlite', str(tmp_path / 'rmake.db')),
                           str(tmp_path / 'contents'))
    db.loadSchema()
    return db


def _job():
    trv = buildtrove.BuildTrove(
        None, 'foo:source', versions.VersionFromString('/localhost@rpl:1/1.0-1'),
        deps.parseFlavor('is: x86'))
    job = buildjob.BuildJob(uuid='uuid-1', owner='me')
    job.addBuildTrove(trv)
    return job, trv


def test_failed_job_and_trove_roundtrip(tmp_path):
    db = _open(tmp_path)
    job, trv = _job()
    db.addJob(job)
    reason = failure.BuildFailed('boom\x00', NASTY)
    job.failureReason = reason
    trv.failureReason = reason
    store = db.jobStore
    store.updateJob(job)
    store.updateTrove(trv)
    db.commit()

    got = store.getJob(job.jobId, withTroves=True)
    assert got.getFailureReason() == reason
    gotTrove = got.iterTroves().__next__()
    assert gotTrove.getFailureReason() == reason


def test_addtrove_with_failure(tmp_path):
    db = _open(tmp_path)
    job, trv = _job()
    db.addJob(job)
    other = buildtrove.BuildTrove(
        job.jobId, 'bar:source',
        versions.VersionFromString('/localhost@rpl:1/1.0-1'),
        deps.parseFlavor('is: x86'))
    other.failureReason = failure.InternalError('x\x00y', NASTY)
    db.jobStore.addTrove(other)
    db.commit()
    got = db.jobStore.getTrove(job.jobId, 'bar:source',
            other.getVersion(), other.getFlavor())
    assert got.getFailureReason() == other.failureReason
