"""The built web app and the HTTP details around it."""

import os

import pytest

from app.config import get_settings


@pytest.fixture
def built_app(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)")
    (tmp_path / "index.html").write_text("<title>Twiggy</title>")
    (tmp_path.parent / "secret.txt").write_text("secret")
    monkeypatch.setattr(get_settings(), "frontend_dist", tmp_path)


def test_app_addresses_survive_a_reload(client, built_app):
    for path in ("/", "/orders", "/restaurants/R001"):
        response = client.get(path)
        assert "Twiggy" in response.text and response.headers["cache-control"] == "no-cache"
    assert client.head("/").status_code == 200  # link previews and uptime checks use HEAD


def test_hashed_files_are_cached_and_missing_ones_are_404(client, built_app):
    assert "immutable" in client.get("/assets/index-abc123.js").headers["cache-control"]
    # An open tab from before a deployment must not get HTML where it expects a script.
    assert client.get("/assets/index-old.js").status_code == 404


def test_a_new_version_is_noticed_even_with_the_same_date_and_size(client, built_app):
    page = get_settings().frontend_dist / "index.html"
    before = client.get("/").headers["etag"]
    date = page.stat().st_mtime
    page.write_text("<title>Twiggi</title>")
    os.utime(page, (date, date))
    assert client.get("/").headers["etag"] != before


def test_nothing_outside_the_build_is_served(client, built_app):
    assert "secret" not in client.get("/%2e%2e/secret.txt").text


def test_security_headers_and_error_shape(client):
    response = client.get("/healthz")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    wrong_method = client.delete("/api/me")
    assert wrong_method.status_code == 405 and wrong_method.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
