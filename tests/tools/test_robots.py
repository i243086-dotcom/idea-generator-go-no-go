from services.tools.robots import allowed


def test_actual_hn_wildcard_json_allow_overrides_root_deny():
    rules = "User-agent: *\nAllow: /*.json$\nAllow: /*.json?*$\nDisallow: /\n"
    assert allowed(
        rules, "https://hacker-news.firebaseio.com/v0/item/8863.json", "IdeaGeneratorAcademic"
    )
    assert allowed(
        rules,
        "https://hacker-news.firebaseio.com/v0/showstories.json?print=pretty",
        "IdeaGeneratorAcademic",
    )
    assert not allowed(
        rules, "https://hacker-news.firebaseio.com/private.html", "IdeaGeneratorAcademic"
    )


def test_specific_groups_longest_path_and_allow_ties():
    rules = "User-agent: *\nDisallow: /\nUser-agent: IdeaGenerator\nDisallow: /private\nAllow: /private/public\nDisallow: /same\nAllow: /same\n"
    assert allowed(rules, "https://example.com/general", "IdeaGeneratorAcademic")
    assert not allowed(rules, "https://example.com/private/data", "IdeaGeneratorAcademic")
    assert allowed(rules, "https://example.com/private/public/data", "IdeaGeneratorAcademic")
    assert allowed(rules, "https://example.com/same", "IdeaGeneratorAcademic")
    assert not allowed(rules, "https://example.com/general", "OtherBot")
