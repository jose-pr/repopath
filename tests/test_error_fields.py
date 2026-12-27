"""A request that gets no answer: the `TimeoutError` or `ConnectionError` has
`errno`, `strerror` and a `filename` that is the path as it prints."""

import errno

import pytest

from http_fakes import FakeTransport
from repo_support import make_path
from repopath import RepoBackend


@pytest.mark.parametrize(
    "failure, error_class, number",
    [
        (
            TimeoutError(errno.ETIMEDOUT, "the request timed out"),
            TimeoutError,
            errno.ETIMEDOUT,
        ),
        (TimeoutError("timed out"), TimeoutError, errno.ETIMEDOUT),
        (
            ConnectionRefusedError(errno.ECONNREFUSED, "refused"),
            ConnectionError,
            errno.ECONNREFUSED,
        ),
        (
            ConnectionError(errno.EHOSTUNREACH, "no such host"),
            ConnectionError,
            errno.EHOSTUNREACH,
        ),
        (ConnectionError("dropped"), ConnectionError, errno.ECONNABORTED),
    ],
    ids=["timeout", "bare-timeout", "refused", "unreachable", "bare-connection"],
)
@pytest.mark.parametrize("kind", ["github", "gitlab", "gitea"])
def test_a_request_with_no_answer(flavor, kind, failure, error_class, number):
    transport = FakeTransport()
    transport.fail = failure
    backend = RepoBackend(transport=transport)
    path = make_path(flavor, kind, "a.txt", backend=backend)
    with pytest.raises(error_class) as info:
        path.stat()
    error = info.value
    assert type(error) is error_class
    assert error.errno == number
    assert type(failure).__name__ in error.strerror
    assert error.filename == str(path)


@pytest.mark.parametrize("scheme", ["github", "gitlab", "gitea"])
def test_the_userinfo_of_a_uri_is_not_in_the_error(scheme):
    pytest.importorskip("uripath")
    uri = pytest.importorskip("repopath.uri")
    transport = FakeTransport()
    transport.fail = ConnectionRefusedError(errno.ECONNREFUSED, "refused")
    cls = {
        "github": uri.GitHubURIPath,
        "gitlab": uri.GitLabURIPath,
        "gitea": uri.GiteaURIPath,
    }[scheme]
    path = cls(
        f"{scheme}://hunter2@git.example/acme/widgets/a.txt",
        backend=RepoBackend(transport=transport),
    )
    with pytest.raises(ConnectionError) as info:
        path.stat()
    error = info.value
    assert error.filename == str(path)
    assert "hunter2" not in f"{error} {error!r} {error.args} {error.filename}"
