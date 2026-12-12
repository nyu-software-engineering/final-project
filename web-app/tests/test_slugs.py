from slugs import make_slug

#slug must be lowercase, no spaces only dashes, checks to see if the generation works right
def test_slug_is_lowercase_with_dashes():
    slug = make_slug("Hausmates Chore Cal")
    assert slug.startswith("hausmates-chore-cal-")

def test_slug_drops_weird_characters():
    slug = make_slug("Tom's House!!")
    assert slug.startswith("toms-house-")

def test_slug_has_4_char_ending():
    slug = make_slug("apartment")
    ending = slug.split("-")[-1]
    assert len(ending) == 4

def test_empty_name_uses_default():
    slug = make_slug("???")
    assert slug.startswith("household-")

# later on should do a test to ensure unique generation but uniqueness is handled in issue 2.7 