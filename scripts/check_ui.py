"""End-to-end regression checks against a running copy. Requires Playwright and Edge."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def check(url):
    course=json.loads((Path(__file__).resolve().parents[1]/"app/data/course.json").read_text(encoding="utf8"))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="msedge",headless=True)
        ctx=browser.new_context(viewport={"width":1440,"height":900},reduced_motion="reduce")
        page=ctx.new_page()
        errors=[]
        requests=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.on("request",lambda request:requests.append(request.url))
        page.goto(url)
        expect(page.get_by_text("800 words")).to_be_visible()
        page.get_by_role("button",name="Nouns",exact=True).click()
        expect(page.locator("[data-noun-cat]")).to_have_count(12)
        expect(page.locator("[data-noun-cat]").first).to_contain_text("Top 207 frequently used nouns")
        page.locator('[data-noun-cat="frequent"]').click()
        nouns=[w for w in course["words"] if w["deck"]=="Nouns"]
        expect(page.get_by_text(f"{len(nouns)} cards",exact=True)).to_be_visible()
        page.get_by_label("English → German").check()
        field=page.get_by_label("Card range")
        for invalid in ["0-2","8-2",f"1-{len(nouns)+1}","2.4","abc","2–"]:
            field.fill(invalid)
            expect(page.locator("#start")).to_be_disabled()
        field.fill("21–40")
        page.get_by_role("button",name="Study 20 cards").click()
        expected={w["en"] for w in nouns[20:40]}
        deferred=page.locator(".word").inner_text()
        page.get_by_role("button",name="Reveal answer").click()
        german=page.locator(".answer").inner_text()
        for name in ["Original", *course["voices"]]:
            key=course["audio"][german] if name=="Original" else course["voices"][name][german]
            with page.expect_response(lambda response:response.url.endswith("/audio/"+key)) as playback:
                page.locator(f'.voice-button[data-voice="{name}"]').click()
            assert playback.value.ok
        page.get_by_role("button",name="Practice again").click()
        expect(page.locator("#count")).to_have_text("0 / 20 recalled")
        for index in range(20):
            prompt=page.locator(".word").inner_text()
            assert (prompt==deferred)==(index==19)
            expected.remove(prompt)
            assert page.locator(".voice-button:visible").count()==0
            page.locator("#action").click()
            expect(page.locator("#answer")).to_be_visible()
            expect(page.locator(".voice-button")).to_have_count(3)
            page.locator("#action").click()
        assert not expected
        expect(page.get_by_role("heading",name="Round complete")).to_be_visible()
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        page.reload()
        page.get_by_role("button",name="Nouns",exact=True).click()
        page.locator('[data-noun-cat="frequent"]').click()
        page.get_by_label("Last selection").check()
        expect(page.locator("#start")).to_have_text("Study 20 cards")
        expect(page.get_by_label("English → German")).to_be_checked()
        # Check Gender mode (excludes plural-only nouns)
        gender_nouns=[w for w in nouns if w.get("detail")!="Plural noun"]
        page.get_by_label("Gender",exact=True).check()
        expect(page.get_by_text(f"{len(gender_nouns)} cards",exact=True)).to_be_visible()
        page.get_by_label("Card range").fill("1")
        page.get_by_role("button",name="Study 1 card").click()
        first_gender=gender_nouns[0]
        expect(page.locator(".cue")).to_have_text("Gender · "+first_gender["en"])
        expect(page.locator(".word")).to_have_text(first_gender["word"])
        assert page.locator(".voice-button:visible").count()==0
        page.locator("#action").click()
        expect(page.locator(".answer")).to_have_text(first_gender["de"])
        expect(page.locator(".voice-button")).to_have_count(3)
        page.keyboard.press("Escape")
        # Check Plural mode (only nouns with a plural form, with 3-voice plural playback)
        plural_nouns=[w for w in nouns if w.get("plural")]
        page.get_by_label("Plural",exact=True).check()
        expect(page.get_by_text(f"{len(plural_nouns)} cards",exact=True)).to_be_visible()
        page.get_by_label("Card range").fill("1")
        page.get_by_role("button",name="Study 1 card").click()
        first_plural=plural_nouns[0]
        expect(page.locator(".cue")).to_have_text("Plural · "+first_plural["en"])
        expect(page.locator(".word")).to_have_text(first_plural["de"])
        assert page.locator(".voice-button:visible").count()==0
        page.locator("#action").click()
        expect(page.locator(".answer")).to_have_text(first_plural["plural"])
        for name in ["Original", *course["voices"]]:
            key=course["audio"][first_plural["plural"]] if name=="Original" else course["voices"][name][first_plural["plural"]]
            with page.expect_response(lambda response:response.url.endswith("/audio/"+key)) as playback:
                page.locator(f'.voice-button[data-voice="{name}"]').click()
            assert playback.value.ok
        page.keyboard.press("Escape")
        page.get_by_label("Last selection").check()
        expect(page.get_by_label("Plural",exact=True)).to_be_checked()
        expect(page.locator("#start")).to_have_text("Study 1 card")
        page.set_viewport_size({"width":360,"height":740})
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        # Return to Nouns index and test a topic category ('Fruits') with offline card photo
        page.keyboard.press("Escape")
        page.locator('[data-noun-cat="fruits"]').click()
        expect(page.get_by_role("heading",name="Fruits")).to_be_visible()
        page.get_by_label("Card range").fill("1")
        with page.expect_response(lambda r:"/media/" in r.url) as media_resp:
            page.locator("#start").click()
        assert media_resp.value.ok
        page.locator("#action").click()
        expect(page.locator(".card-media img")).to_be_visible()
        assert page.evaluate("document.querySelector('.card-media img').naturalWidth > 0")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        # Confirm Conjugations deck is removed from Library
        expect(page.get_by_role("button",name="Conjugations",exact=True)).to_have_count(0)
        # Check Verbs deck with inline covered conjugations and all 3 voices
        page.get_by_role("button",name="Verbs",exact=True).click()
        page.get_by_label("Card range").fill("1")
        page.locator("#start").click()
        expect(page.locator("#verb-panel")).to_be_hidden()
        page.locator("#action").click()
        expect(page.locator("#verb-panel")).to_be_visible()
        expect(page.locator("#verb-group")).to_have_value("Present")
        for _ in range(2):
            page.get_by_role("button",name="Practice again").click()
            expect(page.locator("#count")).to_have_text("0 / 1 recalled")
            expect(page.locator("#answer")).to_be_hidden()
            expect(page.locator("#verb-panel")).to_be_hidden()
            page.get_by_role("button",name="Reveal answer").click()
        # Conjugation cells start covered, reveal on click, and play in Original, Eva, Bernd
        first_conj=page.locator(".conj-cell").first
        assert first_conj.get_attribute("data-revealed")=="false"
        first_conj.click()
        assert first_conj.get_attribute("data-revealed")=="true"
        phrase=first_conj.get_attribute("data-phrase")
        for voice in ["Original", *course["voices"]]:
            page.locator(f'#verb-panel [data-voice-select="{voice}"]').click()
            key=course["audio"][phrase] if voice=="Original" else course["voices"][voice][phrase]
            with page.expect_response(lambda response:response.url.endswith("/audio/"+key)) as resp:
                first_conj.click()
            assert resp.value.ok
        # Switch tense to Subjunctive II · future perfect and check narrow viewport + Infinitive & participles
        page.locator("#verb-group").select_option("Subjunctive II · future perfect")
        expect(page.locator(".conj-cell").first).to_have_attribute("data-revealed","false")
        page.locator("#verb-toggle").click()
        expect(page.locator(".conj-cell").first).to_have_text("ich würde gewesen sein")
        page.locator("#verb-group").select_option("Infinitive & participles")
        page.locator("#verb-toggle").click()
        expect(page.locator("#conj-grid")).to_contain_text("gewesen")
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        page.get_by_role("button",name="Got it",exact=True).click()
        expect(page.locator("#count")).to_have_text("1 / 1 recalled")
        expect(page.get_by_role("heading",name="Round complete")).to_be_visible()
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        # Check complete Pronouns covered-table system
        page.set_viewport_size({"width":1440,"height":900})
        page.get_by_role("button",name="Pronouns",exact=True).click()
        expect(page.get_by_role("heading",name="Pronouns")).to_be_visible()
        expect(page.locator("[data-group]")).to_have_count(7)
        page.locator('[data-group="personal"]').click()
        expect(page.locator("#pronoun-count")).to_have_text("0 / 36 revealed")
        first_cell=page.locator(".pcell").first
        assert first_cell.get_attribute("data-revealed")=="false"
        first_cell.click()
        assert first_cell.get_attribute("data-revealed")=="true"
        expect(page.locator("#pronoun-count")).to_have_text("1 / 36 revealed")
        # Shared voice persists from Verbs ('Bernd'); switch to Original and Eva and verify playback
        expect(page.locator('.pronoun-voice[data-voice="Bernd"]')).to_have_attribute("aria-pressed","true")
        page.locator('.pronoun-voice[data-voice="Original"]').click()
        phrase=first_cell.get_attribute("data-phrase")
        with page.expect_response(lambda r:r.url.endswith("/audio/"+course["audio"][phrase])) as playback:
            first_cell.click()
        assert playback.value.ok
        page.locator('.pronoun-voice[data-voice="Eva"]').click()
        with page.expect_response(lambda r:r.url.endswith("/audio/"+course["voices"]["Eva"][phrase])) as playback:
            first_cell.click()
        assert playback.value.ok
        # Row header toggles the rest of row 0
        page.locator('[data-toggle-row="0:0"]').click()
        expect(page.locator("#pronoun-count")).to_have_text("4 / 36 revealed")
        # Spacebar random-cell drill highlights then reveals
        page.locator("#pronoun-step").click()
        expect(page.locator('.pcell[data-focused="true"]')).to_have_count(1)
        with page.expect_response(lambda r:"/audio/" in r.url) as playback:
            page.locator("#pronoun-step").click()
        assert playback.value.ok
        expect(page.locator("#pronoun-count")).to_have_text("5 / 36 revealed")
        # Reveal all and Hide all
        page.locator("#pronoun-toggle").click()
        expect(page.locator("#pronoun-count")).to_have_text("36 / 36 revealed")
        page.locator("#pronoun-toggle").click()
        expect(page.locator("#pronoun-count")).to_have_text("0 / 36 revealed")
        # Switch category tab to Indefinite and check narrow mobile width
        page.locator('[data-tab="indefinite"]').click()
        expect(page.locator("#pronoun-title")).to_have_text("Indefinite")
        page.set_viewport_size({"width":360,"height":740})
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        page.get_by_role("button",name="Sources & recordings").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        assert not errors,errors
        assert all(request.startswith(url) or request.startswith("data:") for request in requests),requests
        print("Passed a complete 20-card round, range validation, direction, saved selection, narrow layout, compound verb forms, keyboard controls and local-only requests.")
        browser.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",default="http://127.0.0.1:37481/")
    check(parser.parse_args().url)
