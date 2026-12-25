"""Villages can be found by name, by district and by PIN code (owner, 2026-12-25)."""

from app.components.places import interface as places


def test_Given_a_village_When_searched_with_its_district_Then_it_is_found() -> None:
    found = places.search("Vinjanampadu, Guntur")
    assert found and found[0].district == "Guntur" and found[0].timezone == "Asia/Kolkata"
    assert places.get(found[0].id) == found[0]


def test_Given_a_town_When_searched_Then_it_comes_before_villages_of_that_name() -> None:
    assert places.search("Guntur")[0].population > 100_000
    assert places.search("Hyderabad")[0].region == "Telangana"


def test_Given_another_spelling_When_searched_Then_names_that_sound_the_same_are_found() -> None:
    assert any(p.name == "Vinjanampadu" for p in places.search("Vinjanampaadu"))


def test_Given_a_pin_code_When_searched_Then_its_town_and_villages_are_listed() -> None:
    found = places.search("522 101")
    assert found[0].name == "Bapatla"
    assert all(p.pin == "522101" for p in found[1:])


def test_Given_a_district_a_town_does_not_carry_When_searched_Then_the_town_is_still_found() -> None:
    assert any(p.name.startswith("Chebr") for p in places.search("Chebrolu, Guntur"))


def test_Given_every_place_When_loaded_Then_ids_are_unique_and_a_saved_village_keeps_its_pin() -> None:
    everywhere = places._load()[0]
    assert len({p.id for p in everywhere}) == len(everywhere) > 150_000
    assert places.search("Vinjanampadu, Guntur")[0].to_geo()["pin"].startswith("522")
    assert "pin" not in places.search("Hyderabad")[0].to_geo()


def test_Given_a_name_with_its_last_u_When_searched_Then_the_town_written_without_it_is_found() -> None:
    assert {"Kurnool", "Khammam"} <= {p.district for p in places.search("Kodumuru")}
