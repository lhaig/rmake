"""The sqlite job database round-trips non-ASCII names and labels as str."""
from conary import versions
from conary.deps import deps

from rmake.build import buildjob
from rmake.build import buildtrove
from rmake.db import database

NAME = 'zo\xeb:source'


def test_nonascii_trove_roundtrips_as_str(tmp_path):
    db = database.Database(('sqlite', str(tmp_path / 'rmake.db')),
                           str(tmp_path / 'contents'))
    db.loadSchema()
    version = versions.ThawVersion(
        '/localhost@rpl:z\xf6e/1234567890.000:1.0-1')
    trv = buildtrove.BuildTrove(None, NAME, version,
                                deps.parseFlavor('is: x86'))
    job = buildjob.BuildJob(uuid='uu\xefd-1', owner='m\xe9')
    job.addBuildTrove(trv)
    db.addJob(job)
    db.commit()

    got = db.jobStore.getJob(job.jobId, withTroves=True)
    gotTrove = db.jobStore.getTrove(job.jobId, NAME, version,
                                    trv.getFlavor())
    for value in (got.uuid, got.owner, gotTrove.getName(),
                  gotTrove.getVersion().asString()):
        assert type(value) is str
    assert got.uuid == 'uu\xefd-1' and got.owner == 'm\xe9'
    assert gotTrove.getName() == NAME
    assert gotTrove.getVersion().asString() == version.asString()
    assert '\xf6' in gotTrove.getVersion().asString()
    assert next(got.iterTroves()).getName() == NAME

    cu = db.db.cursor()
    rows = cu.execute('SELECT troveName, version FROM BuildTroves').fetchall()
    assert len(rows) == 1
    assert [type(v) for v in rows[0]] == [str, str]
    assert rows[0][0] == NAME and '\xf6' in rows[0][1]
