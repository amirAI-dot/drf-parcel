"""
A request Django itself refuses - too many fields, ``BadRequest``, a
``SuspiciousOperation`` - is a 400, as Django answers it, not a bug.

If these fail, anybody can send a form of two thousand fields, signed in or
not, and each one is answered 500, logged as an unhandled exception and
handed to the reporter: a flood of bug reports nobody caused, while the
attempt never reaches the security log a project watches.
"""

import logging
from typing import Any

import pytest
from django.http import HttpRequest
from django.test import override_settings
from rest_framework.test import APIClient

REPORTED: list[Exception] = []


def reporter(exc: Exception, context: dict[str, Any]) -> None:
    REPORTED.append(exc)


def too_many_fields() -> str:
    """A form body of more fields than Django reads - DATA_UPLOAD_MAX_NUMBER_FIELDS is 1000."""
    return '&'.join(f'field{number}=1' for number in range(1500))


def test_a_form_of_too_many_fields_is_a_400(client: APIClient) -> None:
    response = client.post(
        '/orders/', too_many_fields(), content_type='application/x-www-form-urlencoded'
    )

    assert response.status_code == 400
    assert response.json() == {
        'success': False,
        'status_code': 400,
        'message': 'The request could not be understood.',
        'data': {},
        'error_code': 'bad_request',
    }


@pytest.mark.parametrize('how', ['bad-request', 'suspicious'])
def test_what_django_refuses_in_a_view_is_a_400_saying_nothing_of_it(
    client: APIClient, how: str
) -> None:
    response = client.get(f'/fail/{how}/')

    assert response.status_code == 400
    assert response.json()['error_code'] == 'bad_request'
    assert response.json()['message'] == 'The request could not be understood.'
    assert b'acme-internal' not in response.content
    assert b'passwd' not in response.content


def test_a_suspicious_request_is_told_to_djangos_security_log(
    client: APIClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger='django.security'):
        client.get('/fail/suspicious/')

    [record] = [record for record in caplog.records if record.name.startswith('django.security')]
    assert record.name == 'django.security.SuspiciousFileOperation'
    assert record.levelno == logging.ERROR
    assert 'path traversal' in record.getMessage()
    assert record.exc_info is not None
    assert record.status_code == 400  # type: ignore[attr-defined]
    # Django's own request, as its handlers - AdminEmailHandler - expect.
    assert isinstance(record.request, HttpRequest)  # type: ignore[attr-defined]


def test_a_refused_request_is_not_logged_as_a_bug(
    client: APIClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger='drf_parcel'):
        client.post('/orders/', too_many_fields(), content_type='application/x-www-form-urlencoded')
        client.get('/fail/bad-request/')
        client.get('/fail/suspicious/')

    assert [record for record in caplog.records if record.name == 'drf_parcel'] == []


@override_settings(
    DRF_PARCEL={'REPORTER': 'tests.test_a_request_django_refuses_is_the_clients_fault.reporter'}
)
def test_a_refused_request_is_not_handed_to_the_reporter(client: APIClient) -> None:
    REPORTED.clear()

    client.post('/orders/', too_many_fields(), content_type='application/x-www-form-urlencoded')
    client.get('/fail/bad-request/')
    client.get('/fail/suspicious/')

    assert REPORTED == []


@override_settings(DEBUG=True)
def test_under_debug_it_is_still_the_clients_fault(client: APIClient) -> None:
    response = client.get('/fail/bad-request/')

    assert response.status_code == 400
    assert response.json()['error_code'] == 'bad_request'


@override_settings(DRF_PARCEL={'ERROR_CODES': {'bad_request': 'malformed'}})
def test_its_code_can_be_renamed(client: APIClient) -> None:
    assert client.get('/fail/bad-request/').json()['error_code'] == 'malformed'
