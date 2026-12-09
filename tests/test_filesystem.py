import pytest

from core.filesystem import (
    CLIENT_DOCS_DIR,
    MY_WORK_DIR,
    MY_WORK_SUBDIRS,
    FilesystemError,
    create_client_dir,
    create_project_dir,
    find_client_dirs,
    find_project_dirs,
    missing_client_metadata,
    missing_project_metadata,
    project_folder_name,
)


def test_create_project_tree(tmp_path):
    client = create_client_dir(tmp_path, "akbari")
    proj = create_project_dir(client, "1405-09-18", "keshavarzi-node")

    assert proj.name == "1405-09-18-keshavarzi-node"
    assert (proj / MY_WORK_DIR).is_dir()
    for sub in MY_WORK_SUBDIRS:
        assert (proj / MY_WORK_DIR / sub).is_dir()
    assert (proj / CLIENT_DOCS_DIR).is_dir()


def test_duplicate_project_rejected(tmp_path):
    client = create_client_dir(tmp_path, "akbari")
    create_project_dir(client, "1405-09-18", "keshavarzi-node")
    with pytest.raises(FilesystemError):
        create_project_dir(client, "1405-09-18", "keshavarzi-node")


def test_folder_name():
    assert project_folder_name("1405-09-18", "keshavarzi-node") == (
        "1405-09-18-keshavarzi-node"
    )


def test_find_clients_sorted(tmp_path):
    create_client_dir(tmp_path, "zafari")
    create_client_dir(tmp_path, "akbari")
    names = [p.name for p in find_client_dirs(tmp_path)]
    assert names == ["akbari", "zafari"]


def test_find_projects_only_date_prefixed(tmp_path):
    client = create_client_dir(tmp_path, "akbari")
    create_project_dir(client, "1405-09-18", "keshavarzi-node")
    create_project_dir(client, "1404-01-05", "sakhteman")
    (client / "not-a-project").mkdir()  # پوشهٔ بدون پیشوند تاریخ
    (client / "random-file.txt").write_text("x", encoding="utf-8")

    names = [p.name for p in find_project_dirs(client)]
    # مرتب‌سازی نزولی = جدیدتر اول
    assert names == ["1405-09-18-keshavarzi-node", "1404-01-05-sakhteman"]


def test_missing_metadata_detection(tmp_path):
    client = create_client_dir(tmp_path, "akbari")
    (client / "_client.json").write_text("{}", encoding="utf-8")
    create_client_dir(tmp_path, "no-meta")
    assert missing_client_metadata(tmp_path) == [tmp_path / "no-meta"]

    proj = create_project_dir(client, "1405-09-18", "keshavarzi-node")
    assert missing_project_metadata(client) == [proj]
    (proj / "_project.json").write_text("{}", encoding="utf-8")
    assert missing_project_metadata(client) == []
