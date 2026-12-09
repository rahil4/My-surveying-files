import pytest

from core.jalali import today_str
from core.project import Repository, RepositoryError
from core.search import matches


@pytest.fixture
def repo(tmp_path):
    r = Repository(root=tmp_path)
    r.add_client("اکبری", phone="0912")
    r.add_project("akbari", "کشاورزی نوده", "1405-09-18", crs="UTM 39N")
    return r


class TestClients:
    def test_add_and_get(self, repo):
        c = repo.get_client("akbari")
        assert c.name == "اکبری"
        assert c.phone == "0912"
        assert c.created == today_str()

    def test_auto_slug(self, repo):
        repo.add_client("تهرانی")
        assert repo.get_client("tehrani").name == "تهرانی"

    def test_duplicate_auto_slug(self, repo):
        repo.add_client("اکبری")  # دومی → akbari-2
        c2 = repo.get_client("akbari-2")
        assert c2.name == "اکبری"

    def test_manual_duplicate_slug_rejected(self, repo):
        with pytest.raises(RepositoryError):
            repo.add_client("فرد دیگر", slug="akbari")

    def test_empty_name_rejected(self, repo):
        with pytest.raises(RepositoryError):
            repo.add_client("   ")

    def test_update(self, repo):
        repo.update_client("akbari", phone="0935", address="تهران")
        c = repo.get_client("akbari")
        assert c.phone == "0935" and c.address == "تهران"

    def test_list(self, repo):
        assert [c.slug for c in repo.list_clients()] == ["akbari"]


class TestProjects:
    def test_add_creates_full_tree(self, repo):
        p = repo.get_project("akbari", "1405-09-18-keshavarzi-node")
        assert p.name == "کشاورزی نوده"
        assert p.crs == "UTM 39N"
        assert p.status == "in-progress"
        assert (p.path / "01-my-work" / "cad").is_dir()
        assert (p.path / "02-client-docs").is_dir()

    def test_same_title_other_date(self, repo):
        repo.add_project("akbari", "کشاورزی نوده", "1405-08-01")
        names = [p.folder_name for p in repo.list_projects("akbari")]
        assert len(names) == 2

    def test_same_title_same_date_gets_suffix(self, repo):
        repo.add_project("akbari", "کشاورزی نوده", "1405-09-18")
        names = sorted(p.folder_name for p in repo.list_projects("akbari"))
        assert names == [
            "1405-09-18-keshavarzi-node",
            "1405-09-18-keshavarzi-node-2",
        ]

    def test_bad_date_rejected(self, repo):
        with pytest.raises(RepositoryError):
            repo.add_project("akbari", "پروژه", "1405-99-99")

    def test_bad_client(self, repo):
        with pytest.raises(RepositoryError):
            repo.add_project("nope", "پروژه", "1405-09-18")

    def test_status_change(self, repo):
        p = repo.set_status("akbari", "1405-09-18-keshavarzi-node", "delivered")
        assert p.status == "delivered"
        assert p.status_fa == "تحویل شده"

    def test_bad_status(self, repo):
        with pytest.raises(RepositoryError):
            repo.set_status("akbari", "1405-09-18-keshavarzi-node", "xxx")

    def test_update_metadata(self, repo):
        p = repo.update_project(
            "akbari", "1405-09-18-keshavarzi-node",
            name="کشاورزی نوده (فاز ۲)", crs="UTM 40N",
        )
        assert p.name == "کشاورزی نوده (فاز ۲)"
        assert p.crs == "UTM 40N"


class TestSearch:
    def test_search_persian(self, repo):
        clients, projects = repo.search("اکبری")
        assert any(c.slug == "akbari" for c in clients)

    def test_search_latin(self, repo):
        clients, projects = repo.search("akbari")
        assert any(c.slug == "akbari" for c in clients)

    def test_search_project_fa(self, repo):
        _, projects = repo.search("کشاورزی")
        assert len(projects) == 1
        assert projects[0][1].name == "کشاورزی نوده"

    def test_search_project_slug(self, repo):
        _, projects = repo.search("keshavarzi")
        assert len(projects) == 1

    def test_search_crs(self, repo):
        _, projects = repo.search("UTM")
        assert len(projects) == 1

    def test_search_arabic_variant(self, repo):
        clients, _ = repo.search("اكبری")  # ي عربی
        assert any(c.slug == "akbari" for c in clients)

    def test_search_status_filter(self, repo):
        repo.set_status("akbari", "1405-09-18-keshavarzi-node", "delivered")
        _, delivered = repo.search("", status="delivered")
        assert len(delivered) == 1
        _, running = repo.search("", status="in-progress")
        assert running == []

    def test_no_match(self, repo):
        clients, projects = repo.search("هیچ‌چیز-اینجا")
        assert clients == [] and projects == []


class TestMatches:
    def test_both_languages(self):
        assert matches("اکبری", name="اکبری", slug="akbari")
        assert matches("akbari", name="اکبری", slug="akbari")
        assert matches("اكبری", name="اکبری", slug="akbari")  # عربی
        assert not matches("محمدی", name="اکبری", slug="akbari")

    def test_empty_query_matches_everything(self):
        assert matches("", name="اکبری", slug="akbari")


class TestRepair:
    def test_repair_client(self, tmp_path):
        repo = Repository(root=tmp_path)
        (tmp_path / "dastmalian").mkdir()
        c = repo.repair_client_metadata("dastmalian")
        assert c.name == "dastmalian"
        assert (tmp_path / "dastmalian" / "_client.json").exists()

    def test_repair_project(self, repo):
        proj_path = repo.root / "akbari" / "1405-09-18-keshavarzi-node"
        (proj_path / "_project.json").unlink()
        p = repo.repair_project_metadata("akbari", proj_path.name)
        assert p.slug == "keshavarzi-node"
        assert p.created == "1405-09-18"

    def test_corrupt_meta_list_shows_broken(self, repo):
        meta = repo.root / "akbari" / "_client.json"
        meta.write_text("{broken", encoding="utf-8")
        clients = repo.list_clients()
        assert "خراب" in clients[0].name
