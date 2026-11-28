import pandas as pd

from tagatrend import discover, related


def test_words_drop_the_term_and_filler():
    found = related.words([["lodi meaning", 100], ["lodi 646 casino login", 40]], "Lodi")
    assert found == {"646", "casino", "login"}


def test_overlap_is_jaccard_or_none():
    assert related.overlap({"a", "b"}, {"b", "c"}) == 1 / 3
    assert related.overlap(set(), {"a"}) is None


def test_summarize_flags_a_wave_about_something_else():
    pulled = [
        ("All time", pd.Timestamp("2004-01-01"), pd.Timestamp("2026-11-27"),
         {"top": [["lodi meaning", 100]], "rising": []}),
        ("Peak", pd.Timestamp("2017-08-01"), pd.Timestamp("2017-12-31"),
         {"top": [["lodi petmalu", 100], ["lodi meaning", 80], ["lodi werpa", 30]], "rising": []}),
        ("Wave Nov 2022", pd.Timestamp("2022-10-01"), pd.Timestamp("2022-12-31"),
         {"top": [["lodi 646 casino", 100], ["lodi 646 login", 70]], "rising": []}),
    ]
    report = related.summarize("Lodi", pulled)
    wave = report["windows"][2]
    assert wave["overlap_with_peak"] == 0 and wave["drift"] and report["drifted"]
    assert report["windows"][1]["overlap_with_peak"] is None  # the peak is the reference


def test_a_wave_with_the_same_meaning_is_not_flagged():
    same = {"top": [["naol meaning", 100], ["naol sana all", 50]], "rising": []}
    pulled = [("Peak", pd.Timestamp("2020-01-01"), pd.Timestamp("2020-05-31"), same),
              ("Wave Jan 2022", pd.Timestamp("2021-12-01"), pd.Timestamp("2022-02-28"), same)]
    assert not related.summarize("Naol", pulled)["drifted"]


def test_check_windows_are_all_time_peak_then_waves_in_order():
    monthly = pd.Series(2.0, index=pd.date_range("2015-01-01", "2024-12-01", freq="MS"))
    monthly["2017-10-01"] = 100
    monthly["2023-03-01"] = 60
    monthly["2020-06-01"] = 30
    labels = [w[0] for w in related.check_windows(monthly, 2017, end="2024-12-31")]
    assert labels == ["All time", "Peak", "Wave Jun 2020", "Wave Mar 2023"]


def test_strip_lookup_keeps_only_the_word():
    assert discover.strip_lookup("esmiringhoy meaning") == "esmiringhoy"
    assert discover.strip_lookup("haze in tagalog") == "haze"
    assert discover.strip_lookup("ibig sabihin ng badap") == "badap"
    assert discover.strip_lookup("translate tagalog to english correct grammar voice") is None
    assert discover.strip_lookup("2026 meaning") is None


def test_candidates_merge_seeds_and_skip_known_terms():
    results = {("meaning", "today 3-m"): [["peemak meaning", 300], ["lodi meaning", 900]],
               ("tagalog", "today 3-m"): [["peemak tagalog", 1750]],
               ("tagalog", "now 7-d"): [["haze in tagalog", 1350]]}
    rows = discover.candidates(results, known=["Lodi"])
    assert [r["term"] for r in rows] == ["peemak", "haze"]
    assert rows[0]["growth_pct"] == 1750 and len(rows[0]["seen_in"]) == 2
