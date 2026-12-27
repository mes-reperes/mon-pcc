"""
Mon PCC — tests de bout en bout (navigateur Chromium, taille téléphone).

Usage : python3 -m http.server 8765 (à la racine du dépôt), puis
        python3 tests/run_tests.py [http://localhost:8765/]
Chaque test démarre d'un navigateur vierge. Le script s'arrête avec un code
d'erreur si un test échoue ou si une page produit une erreur JavaScript.
"""
import io
import json
import sys
import traceback

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
FR = dict(locale='fr-FR', timezone_id='Europe/Paris')
EN = dict(locale='en-GB', timezone_id='Europe/London')
ROUTES = ['#/', '#/demarche', '#/etape/0', '#/etape/6', '#/etape/7', '#/plan', '#/boite-outils', '#/ressources',
          '#/mon-espace-sante', '#/partager', '#/reglages', '#/apropos', '#/confidentialite', '#/crise',
          '#/entretien', '#/versions', '#/professionnels', '#/installer']
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def seed(page, data):
    page.goto(BASE)
    page.evaluate('p => localStorage.setItem("monpcc.v1", p)', json.dumps(
        {'plan': {'version': 1, 'created': '2026-10-01T10:00:00.000Z', 'updated': '2026-10-20T10:00:00.000Z',
                  'contentUpdated': '2026-10-20T10:00:00.000Z', 'data': data}}))
    page.reload()


def wait_until(page, expr, timeout=5000):
    """Attend qu'une expression soit vraie (wait_for_function est bloqué par la CSP stricte du site)."""
    for _ in range(timeout // 100):
        if page.evaluate(expr):
            return
        page.wait_for_timeout(100)
    raise AssertionError('délai dépassé : ' + expr)


def download(page, click):
    with page.expect_download() as dl:
        click()
    return dl.value.path().read_bytes()


@test
def no_errors_on_any_page(ctx, page, errors):
    for opts in (FR, EN):
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844})
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': 'adulte', 'difficultes': ['x'], 'strategies': {'moi': ['y']}})
        for r in ROUTES:
            p.goto(BASE + r)
            p.wait_for_timeout(150)
        c.close()


@test
def examples_hidden_until_asked(ctx, page, errors):
    page.goto(BASE)
    page.click('[data-act=start][data-v=adulte]')
    page.goto(BASE + '#/etape/3')
    assert page.locator('.chip').count() == 0, 'les exemples doivent être cachés'
    page.click('[data-act=examples]')
    page.click('.chip >> nth=0')
    page.fill('#free-_', 'Avec mes mots')
    page.click('form.free button')
    page.goto(BASE + '#/plan')
    doc = page.inner_text('.doc')
    assert 'Avec mes mots' in doc and 'Le manque de sommeil' in doc


@test
def pdf_and_summary(ctx, page, errors):
    seed(page, {'version': 'adulte', 'coordonnees': {'prenom': 'Léa'}, 'difficultes': ['a'] * 5,
                'soinsEvites': [{'soin': 'Contention', 'raison': 'souvenir'}], 'alternatives': ['Calme'],
                'aide': {'proches': [{'nom': 'Julie', 'tel': '0611111111'}]}})
    page.goto(BASE + '#/plan')
    page.click('[data-act=pdf-save]')
    page.check('input[value=none]')
    pdf = download(page, lambda: page.click('#modal button[value=ok]'))
    assert pdf.startswith(b'%PDF')
    page.click('[data-act=summary-save]')
    page.check('input[value=none]')
    summ = download(page, lambda: page.click('#modal button[value=ok]'))
    reader = PdfReader(io.BytesIO(summ))
    assert len(reader.pages) == 1, 'la synthèse doit tenir sur une page'
    assert 'Contention' in reader.pages[0].extract_text()


@test
def english_version(ctx, page, errors):
    c = ctx.browser.new_context(**EN, viewport={'width': 390, 'height': 844})
    p = c.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(BASE)
    assert p.evaluate('document.documentElement.lang') == 'en'
    p.click('[data-act=start][data-v=adulte]')
    p.goto(BASE + '#/etape/2')
    assert 'For what mental health and/or addiction problems do I receive treatment for?' in p.inner_text('.question')
    p.goto(BASE + '#/ressources')
    assert 'United Kingdom' in p.inner_text('.country-line')
    p.click('#menu-btn')
    p.click('[data-act=lang-switch]')
    assert p.evaluate('document.documentElement.lang') == 'fr'
    c.close()


@test
def french_helplines_up_to_date(ctx, page, errors):
    """Horaires vérifiés le 27 décembre 2026 ; le 3020 n'est plus proposé (3018, numéro unique du harcèlement)."""
    for lang, always, evening, eleven in (('fr-FR', '24 h/24', 'de 9 h à 23 h', 'de 8 h à 23 h'),
                                          ('en-GB', '24/7', '9 am to 11 pm', '8 am to 11 pm')):
        c = ctx.browser.new_context(locale=lang, timezone_id='Europe/Paris', viewport={'width': 390, 'height': 844})
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '#/ressources')
        for tel, hours in (('3919', always), ('3018', evening), ('0980980930', eleven), ('0800231313', eleven), ('0974751313', eleven)):
            item = p.locator('.res-item', has=p.locator(f'a[href="tel:{tel}"]')).inner_text()
            assert hours in item, f'{tel} ({lang}) : {item}'
        assert not p.locator('a[href="tel:3020"]').count(), '3020 retiré'
        c.close()


@test
def accessibility_off_by_default(ctx, page, errors):
    page.goto(BASE)
    page.click('[data-act=start][data-v=adulte]')
    page.goto(BASE + '#/etape/6')
    assert page.locator('.tts-btn, .mic-btn, .q-easy').count() == 0, 'options d’accessibilité visibles par défaut'
    assert page.evaluate('document.documentElement.dataset.text') == 'm'
    page.goto(BASE + '#/reglages')
    page.check('[data-act=easy]')
    page.goto(BASE + '#/etape/6')
    assert page.locator('.q-easy').count() == 1


@test
def teen_version(ctx, page, errors):
    page.goto(BASE)
    page.click('[data-act=start][data-v=ado]')
    page.goto(BASE + '#/etape/0')
    assert 'sur 10' in page.inner_text('.step-count')


@test
def protection_and_crisis_screen(ctx, page, errors):
    seed(page, {'version': 'adulte', 'strategies': {'moi': ['Je marche']},
                'boiteOutils': [{'kind': 'citation', 'text': 'Une respiration à la fois.'}]})
    page.goto(BASE + '#/reglages')
    page.fill('[name=c1]', 'abcdef')
    page.fill('[name=c2]', 'abcdef')
    page.click('form[data-act=protect] button')
    page.wait_for_timeout(1500)
    page.click('[data-act=lock-now]')
    assert page.locator('.btn-crisis').count() == 0, 'sans option, pas d’accès sans code'
    page.fill('[name=code]', 'mauvais')
    page.click('form[data-act=unlock] button')
    page.wait_for_selector('.error:not([hidden])')
    page.fill('[name=code]', 'abcdef')
    page.click('form[data-act=unlock] button')
    page.wait_for_timeout(1500)
    page.goto(BASE + '#/reglages')
    page.check('[data-act=crisis-open]')
    page.click('[data-act=lock-now]')
    page.click('.btn-crisis')
    assert 'Je marche' in page.inner_text('.crisis-list')
    raw = page.evaluate('localStorage.getItem("monpcc.v1")')
    assert 'Je marche' not in raw, 'le plan doit rester chiffré'


@test
def help_resources_stay_open_when_locked(ctx, page, errors):
    for version, opts, back in (('adulte', FR, 'Saisir mon code'), ('ado', EN, 'Enter my code')):
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844})
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': version, 'difficultes': ['SECRET'], 'strategies': {'moi': ['SECRET'], 'pros': ['SECRET 3114']},
                 'aide': {'garde': [{'nom': 'SECRET', 'tel': '3114'}]}})
        p.goto(BASE + '#/reglages')
        p.fill('[name=c1]', 'abcdef')
        p.fill('[name=c2]', 'abcdef')
        p.click('form[data-act=protect] button')
        p.wait_for_timeout(1500)
        p.reload()
        p.wait_for_selector('form[data-act=unlock]')
        p.click('.emergency .res-link')
        p.wait_for_selector('.res-list a[href^="tel:"]')
        assert p.locator('[data-act=res-add], .res-added').count() == 0, 'rien du plan sur la page verrouillée'
        for r in ('ressources', 'professionnels', 'partager', 'apropos', 'installer', 'confidentialite'):
            p.goto(BASE + '#/' + r)
            p.wait_for_timeout(100)
            assert p.locator('form[data-act=unlock]').count() == 0, r
            assert 'SECRET' not in p.inner_text('body'), r
            assert back in p.inner_text('.nav-bottom >> nth=-1'), r
        for r in ('plan', 'etape/0', 'boite-outils', 'reglages', 'entretien', 'versions', 'crise', 'prevenir', 'ecran-verrouille', 'mon-espace-sante'):
            p.goto(BASE + '#/' + r)
            p.wait_for_timeout(100)
            assert p.locator('form[data-act=unlock]').count() == 1, r + ' doit rester verrouillée'
        # Depuis le menu, puis retour et déverrouillage
        p.click('#menu-btn')
        assert not p.inner_text('#menu-steps').strip(), 'étapes du plan absentes du menu verrouillé'
        p.click('#menu a[href="#/ressources"]')
        p.click('.nav-bottom a')
        p.fill('[name=code]', 'abcdef')
        p.click('form[data-act=unlock] button')
        p.wait_for_selector('form[data-act=unlock]', state='detached')
        p.goto(BASE + '#/ressources')
        p.wait_for_timeout(100)
        assert p.locator('[data-act=res-add]').count() > 0, 'ajout au plan possible après le code'
        # Verrouillage automatique sur cette page : elle reste ouverte, sans rien du plan
        p.evaluate("""() => { const n = Date.now; const hide = (v) => { Object.defineProperty(document, 'hidden', { value: v, configurable: true });
            document.dispatchEvent(new Event('visibilitychange')); }; hide(true); Date.now = () => n() + 3600e3; hide(false); }""")
        assert p.locator('.res-list').count() > 0 and p.locator('[data-act=res-add], .res-added').count() == 0, 'verrouillage automatique'
        c.close()


@test
def toolbox_dialogs(ctx, page, errors):
    page.goto(BASE)
    page.click('[data-act=start][data-v=adulte]')
    page.goto(BASE + '#/boite-outils')
    page.click('[data-act=tb-link-new]')
    page.fill('#tb-url', 'pas un lien')
    page.click('#modal button[value=ok]')
    assert page.is_visible('#tb-url-err')
    page.fill('#tb-url', 'example.org')
    page.click('#modal button[value=ok]')
    page.click('[data-act=tb-quote-new]')
    page.fill('#tb-qtext', 'Une phrase qui m’aide')
    page.click('#modal button[value=ok]')
    wait_until(page, 'document.querySelectorAll(".tbv-cell").length === 2')


@test
def album_with_photos_and_videos(ctx, page, errors):
    png = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010806000000'
                        '1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082')
    page.goto(BASE)
    page.click('[data-act=start][data-v=adulte]')
    page.goto(BASE + '#/boite-outils')
    page.set_input_files('[data-act=tb-album-new]', files=[
        {'name': 'a.png', 'mimeType': 'image/png', 'buffer': png},
        {'name': 'b.webm', 'mimeType': 'video/webm', 'buffer': b'\x1a\x45\xdf\xa3' + b'\0' * 64}])
    wait_until(page, '(JSON.parse(localStorage.getItem("monpcc.v1") || "{}").plan?.data.boiteOutils || []).length === 1')
    album = page.evaluate('JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.boiteOutils[0]')
    assert album['kind'] == 'album' and [bool(p.get('video')) for p in album['photos']] == [False, True], album
    assert page.locator('.album-ed-th video').count() == 1, 'vidéo visible en mode modification'
    page.click('.edit-float')
    assert page.locator('.album-th video').count() == 1 and page.locator('.album-play').count() == 1
    assert '1 photo, 1 vidéo' in page.inner_text('.tbv-album')
    page.click('.album-th >> nth=1')
    assert page.locator('#lightbox .lb-stage video').count() == 1
    page.click('[data-lb=next]')
    assert page.locator('#lightbox .lb-stage img').count() == 1
    page.click('[data-lb=close]')


@test
def signed_versions(ctx, page, errors):
    seed(page, {'version': 'adulte', 'difficultes': ['Angoisse'],
                'signature': {'signataires': [{'nom': 'Léa', 'role': 'Usagère'}]}})
    page.goto(BASE + '#/etape/13')
    page.click('[data-act=sign]')
    box = page.locator('#sigpad canvas').bounding_box()
    page.mouse.move(box['x'] + 20, box['y'] + 40)
    page.mouse.down()
    page.mouse.move(box['x'] + 150, box['y'] + 80, steps=8)
    page.mouse.up()
    page.click('[data-sig=ok]')
    page.goto(BASE + '#/etape/2')
    page.fill('#free-_', 'Insomnie')
    page.click('form.free button')
    page.wait_for_timeout(500)
    page.goto(BASE + '#/versions')
    assert 'Insomnie' in page.inner_text('.diff-steps')


@test
def changes_between_two_signatures(ctx, page, errors):
    seed(page, {'version': 'adulte', 'difficultes': ['Angoisse'],
                'signature': {'signataires': [{'nom': 'Léa', 'sig': 'data:image/png;base64,iVBORw0KGgo=',
                                               'signedAt': '2026-10-21T10:00:00.000Z'}]}})
    wait_until(page, '(JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.versions || []).length === 1')
    page.goto(BASE + '#/etape/2')
    page.fill('#free-_', 'Insomnie')
    page.click('form.free button')
    page.goto(BASE + '#/etape/13')
    page.click('[data-act=sign]')
    box = page.locator('#sigpad canvas').bounding_box()
    page.mouse.move(box['x'] + 20, box['y'] + 40)
    page.mouse.down()
    page.mouse.move(box['x'] + 150, box['y'] + 80, steps=8)
    page.mouse.up()
    page.click('[data-sig=ok]')
    page.goto(BASE + '#/versions/1')
    assert 'Insomnie' in page.inner_text('.diff-steps')


@test
def appointment_mode_is_temporary(ctx, page, errors):
    page.goto(BASE)
    page.click('[data-act=start][data-v=adulte]')
    page.goto(BASE + '#/entretien')
    page.click('[data-act=talk-toggle]')
    assert page.evaluate('document.documentElement.dataset.text') == 'l'
    page.goto(BASE + '#/plan')
    assert page.is_visible('.talk-bar')
    page.click('.talk-bar [data-act=talk-end]')
    assert page.evaluate('document.documentElement.dataset.text') == 'm'
    page.goto(BASE + '#/entretien')
    page.click('[data-act=talk-toggle]')
    page.reload()
    assert page.evaluate('document.documentElement.dataset.text') == 'm', 'le mode entretien ne doit pas rester'


@test
def review_reminder_with_chosen_date(ctx, page, errors):
    seed(page, {'version': 'adulte', 'difficultes': ['x'], 'signature': {'date': '2026-10-21', 'signataires': []}})
    page.click('[data-act=review-ics]')
    assert page.is_visible('#rem-date')
    assert page.input_value('#rem-date') == '2027-04-21', 'date par défaut : 6 mois après la signature'
    page.fill('#rem-date', '2027-03-15')
    page.fill('#rem-title', 'Relecture')
    ctx.route('https://calendar.google.com/**', lambda r: r.fulfill(body='ok'))  # pas d'accès au réseau en test
    with ctx.expect_page() as popup:
        page.click('[data-rem=google]')
    url = popup.value.url
    assert 'calendar.google.com' in url and 'dates=20270315/20270316' in url and 'text=Relecture' in url, url
    popup.value.close()
    wait_until(page, 'JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.rappel?.date === "2027-03-15"')
    assert '15/03/2027' in page.inner_text('.review') or '15 mars 2027' in page.inner_text('.review')
    page.click('[data-act=review-ics]')
    assert page.input_value('#rem-date') == '2027-03-15', 'la date choisie est gardée'
    ics = download(page, lambda: page.click('[data-rem=ics]')).decode()
    assert 'DTSTART;VALUE=DATE:20270315' in ics and 'SUMMARY:Relecture' in ics


@test
def examples_follow_country(ctx, page, errors):
    def chips(country, version, step):
        page.goto(BASE)
        page.evaluate(f'localStorage.clear(); localStorage.setItem("monpcc.country", "{country}")')
        page.reload()
        page.click(f'[data-act=start][data-v={version}]')
        page.goto(BASE + f'#/etape/{step}')
        for b in page.locator('[data-act=examples]').all():
            b.click()
        return page.inner_text('main')
    fr = chips('FR', 'adulte', 7)
    assert 'CMP de mon secteur' in fr
    be = chips('BE', 'adulte', 7)
    assert 'CMP' not in be and 'Service de santé mentale (SSM) de ma région' in be
    assert 'Je me rends au service de santé mentale (SSM)' in chips('BE', 'adulte', 6)
    ado = chips('GB', 'ado', 6)
    assert 'Childline (0800 1111)' in ado and 'Samaritans' in ado and '3114' not in ado and 'Maison des adolescents' not in ado
    assert '@' not in chips('INT', 'ado', 6)
    qc = chips('QC', 'ado', 1)
    assert 'DPJ' in qc and 'ASE' not in qc
    assert 'Référent·e de l’aide sociale à l’enfance (ASE)' in chips('FR', 'ado', 1)


@test
def lock_screen_wallpaper_and_note(ctx, page, errors):
    seed(page, {'version': 'adulte', 'strategies': {'moi': ['Je respire']},
                'aide': {'proches': [{'nom': 'Julie', 'lien': 'ma sœur', 'tel': '06 12 34 56 78'}]}})
    page.goto(BASE + '#/reglages')
    page.click('a[href="#/ecran-verrouille"]')
    wait_until(page, '(document.querySelector("#lk-img")?.src || "").startsWith("data:image/png")')
    assert 'Julie' in page.input_value('#lk-note') and '06 12 34 56 78' in page.input_value('#lk-note')
    page.check('input[name=lk-level][value=detaille]')
    assert page.is_visible('#lk-strat')
    png = download(page, lambda: page.click('[data-act=lk-save]'))
    assert png[:4] == b'\x89PNG'
    wait_until(page, '!!JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.ecranVerrouille?.at')
    seed(page, {'version': 'ado', 'information': [{'qui': 'Ma référente', 'comment': '07 11 22 33 44'}]})
    page.goto(BASE + '#/ecran-verrouille')
    assert 'Ma référente' in page.inner_text('#fond-ecran')


@test
def imported_backup_is_sanitized(ctx, page, errors):
    """Une sauvegarde modifiée ne doit garder que les liens http(s) et les fichiers photo, vidéo ou son."""
    import tempfile, os
    bk = {'app': 'mon-pcc', 'plan': {'version': 1, 'data': {'version': 'adulte', 'boiteOutils': [
        {'kind': 'lien', 'url': 'javascript:alert(1)', 'title': 'piège'},
        {'kind': 'lien', 'url': 'https://example.org/', 'title': 'ok'}]}},
        'media': [{'id': 'm1', 'data': 'data:text/html;base64,PHNjcmlwdD4='}]}
    f = os.path.join(tempfile.mkdtemp(), 'sauvegarde.json')
    open(f, 'w').write(json.dumps(bk))
    page.goto(BASE + '#/reglages')
    page.set_input_files('input[data-act=import]', f)
    wait_until(page, '!!JSON.parse(localStorage.getItem("monpcc.v1") || "{}").plan')
    items = page.evaluate('JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.boiteOutils')
    assert [i['url'] for i in items] == ['https://example.org/']
    page.goto(BASE + '#/boite-outils')
    page.wait_for_timeout(200)
    assert 'javascript:' not in page.content()


@test
def feedback_link_with_warning(ctx, page, errors):
    """« Donner mon avis » : en bas de page et dans À propos, avertissement avant d'ouvrir Framaforms."""
    for lang, label in (('fr', 'Donner mon avis (anonyme)'), ('en', 'Give feedback (anonymous)')):
        c = ctx.browser.new_context(**(FR if lang == 'fr' else EN), viewport={'width': 390, 'height': 844})
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        c.route('https://framaforms.org/**', lambda r: r.fulfill(body='ok', content_type='text/html'))
        p.goto(BASE + '#/apropos')
        p.wait_for_timeout(300)
        assert p.locator('.footer a[data-act=avis]').inner_text() == label
        assert p.locator('#app a[data-act=avis]').count() == 1
        p.click('.footer a[data-act=avis]')
        assert p.is_visible('#modal')
        assert 'Framaforms' in p.inner_text('#modal')
        assert len(c.pages) == 1  # rien n'est ouvert avant d'avoir accepté
        with c.expect_page() as pg:
            p.click('#modal button[value=ok]')
        pg.value.wait_for_url('**/mon-pcc-donner-mon-avis-*')
        c.close()


@test
def alert_someone_from_crisis_screen(ctx, page, errors):
    """Prévenir un proche : message préparé, WhatsApp avec position, envoi groupé, pas de message aux numéros courts."""
    for lang in ('fr', 'en'):
        c = ctx.browser.new_context(**(FR if lang == 'fr' else EN), viewport={'width': 390, 'height': 844},
                                    geolocation={'latitude': 47.5, 'longitude': -0.55}, permissions=['geolocation'])
        c.route('https://wa.me/**', lambda r: r.fulfill(body='ok', content_type='text/html'))
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.add_init_script("localStorage.setItem('monpcc.country', 'FR')")
        seed(p, {'version': 'adulte', 'aide': {'proches': [{'nom': 'Julie', 'lien': 'sœur', 'tel': '06 12 34 56 78'},
                                                          {'nom': 'Sam', 'tel': '07 11 22 33 44'}],
                                               'garde': [{'nom': 'SAMU', 'tel': '15'}]}})
        p.goto(BASE + '#/crise')
        p.wait_for_timeout(300)
        assert p.locator('[data-act=al-send][data-ch=sms]').count() == 2  # pas pour le 15
        assert p.locator('[data-act=al-group]').count() == 0  # groupe pas encore choisi
        p.goto(BASE + '#/prevenir')
        p.fill('#al-msg', 'Test : appelle-moi')
        p.check('input[name=al-app][value=whatsapp]')
        p.check('input[name=al-grp] >> nth=0')
        p.check('input[name=al-grp] >> nth=1')
        p.check('input[data-act=al-pos]')
        p.wait_for_timeout(600)
        d = p.evaluate('JSON.parse(localStorage.getItem("monpcc.v1")).plan')
        assert d['data']['alerte']['message'] == 'Test : appelle-moi'
        assert d['contentUpdated'] == '2026-10-20T10:00:00.000Z'  # hors contenu signé
        p.goto(BASE + '#/crise')
        p.wait_for_timeout(300)
        assert 'Julie' in p.inner_text('[data-act=al-group]') and 'Sam' in p.inner_text('[data-act=al-group]')
        wait_until(p, '(document.getElementById("al-pos-state")?.textContent || "").length > 20')
        p.click('[data-act=al-send][data-ch=whatsapp] >> nth=0')
        p.wait_for_url('https://wa.me/**')
        url = p.url
        assert url.startswith('https://wa.me/33612345678?text=') and 'openstreetmap' in url and 'appelle-moi' in url, url
        c.close()
    # version ado : numéro repris du champ « comment »
    seed(page, {'version': 'ado', 'information': [{'qui': 'Ma référente', 'comment': '07 11 22 33 44'}]})
    page.goto(BASE + '#/crise')
    page.wait_for_timeout(300)
    assert page.locator('[data-act=al-send]').count() == 1


IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
ANDROID_UA = 'Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36'

FAKE_CAPACITOR = """
window.__shared = [];
window.Capacitor = {
  isNativePlatform: () => true,
  getPlatform: () => 'android',
  Plugins: {
    Filesystem: {
      writeFile: async (o) => ({ uri: 'file:///cache/' + o.path, size: o.data.length }),
      rmdir: async () => {},
    },
    Share: { share: async (o) => { window.__shared.push(o); return {}; } },
  },
};
"""


@test
def installation_guide(ctx, page, errors):
    """Guide d'installation : iPhone en premier sur iPhone, Android en premier sur Android, accessible depuis le bandeau et les Réglages."""
    for lang, ua in (('fr', IPHONE_UA), ('en', IPHONE_UA), ('fr', ANDROID_UA)):
        c = ctx.browser.new_context(**(FR if lang == 'fr' else EN), viewport={'width': 390, 'height': 844},
                                    user_agent=ua, is_mobile=True, has_touch=True)
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE)
        p.wait_for_selector('#install-banner:not([hidden])', timeout=6000)
        p.click('#install-banner [data-act=ib-guide]')
        p.wait_for_url('**#/installer')
        assert p.is_hidden('#install-banner')
        first = p.locator('#app section.card[id]').first.get_attribute('id')
        text = p.inner_text('#app')
        if ua == IPHONE_UA:
            assert first == 'iphone', first
            assert ('Sur l’écran d’accueil' in text) if lang == 'fr' else ('Add to Home Screen' in text)
            assert ('Exporter une sauvegarde' in text) if lang == 'fr' else ('Export a backup' in text)
        else:
            assert first == 'android', first
        p.goto(BASE + '#/reglages')
        p.click('a[href="#/installer"]')
        p.wait_for_url('**#/installer')
        if ua == IPHONE_UA:
            p.click('#iphone a[href="#/reglages/sauvegarde"]')
            p.wait_for_url('**#/reglages/sauvegarde')
            p.wait_for_selector('#sauvegarde', state='visible')
        c.close()


@test
def native_app_adaptations(ctx, page, errors):
    """Dans l'application (Capacitor simulé) : partage natif à la place du téléchargement, adresse publique, pas d'installation proposée."""
    c = ctx.browser.new_context(**FR, viewport={'width': 390, 'height': 844}, user_agent=ANDROID_UA, is_mobile=True, has_touch=True)
    c.add_init_script(FAKE_CAPACITOR)
    p = c.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    seed(p, {'version': 'adulte', 'difficultes': ['x']})
    assert p.evaluate('document.documentElement.dataset.native') == 'android'
    p.wait_for_timeout(3000)
    assert p.is_hidden('#install-banner'), 'pas de bandeau d’installation dans l’application'
    p.goto(BASE + '#/reglages')
    assert 'Mon PCC est installé sur cet appareil' in p.inner_text('#app')
    assert p.locator('[data-act=ex-offline]').count() == 0
    p.click('[data-act=export]')
    wait_until(p, 'window.__shared.length === 1')
    shared = p.evaluate('window.__shared[0]')
    assert len(shared['files']) == 1 and shared['files'][0].startswith('file:///cache/partage/'), shared
    assert shared['files'][0].endswith('.json')
    p.goto(BASE + '#/partager')
    p.wait_for_timeout(300)
    assert 'mes-reperes.github.io/mon-pcc' in p.inner_text('#app')
    assert p.evaluate("import('./js/exercises.js').then(m => m.BOUSSOLE_BASE)") == 'https://mes-reperes.github.io/ma-boussole-bien-etre/'
    c.close()


@test
def backup_reminder(ctx, page, errors):
    """Rappel de sauvegarde : absent d'un plan à peine commencé, clos par l'export, masquable et réaffichable."""
    seed(page, {'version': 'adulte', 'difficultes': ['x']})
    assert page.locator('#rappel-sauvegarde').count() == 0, 'pas de rappel pour un plan à peine commencé'
    data = {'version': 'adulte', 'difficultes': ['x'], 'declencheurs': ['y'], 'strategies': {'moi': ['z']}}
    seed(page, data)
    assert page.is_visible('#rappel-sauvegarde')
    page.click('[data-act=backup-later]')
    assert page.locator('#rappel-sauvegarde').count() == 0
    page.wait_for_timeout(500)
    page.goto(BASE + '#/reglages')
    assert 'Rappel de sauvegarde' in page.inner_text('#avertissements')
    page.click('[data-act=warnings-reset]')
    page.goto(BASE + '#/plan')
    bk = json.loads(download(page, lambda: page.click('#rappel-sauvegarde [data-act=export]')))
    assert bk['plan']['data']['suivi']['sauvegarde']
    assert page.locator('#rappel-sauvegarde').count() == 0
    page.goto(BASE + '#/reglages')
    assert 'Dernière sauvegarde' in page.inner_text('#sauvegarde')
    # modifié plus de 7 jours après la dernière sauvegarde
    seed(page, {**data, 'suivi': {'sauvegarde': '2026-10-01T10:00:00.000Z'}})
    page.goto(BASE + '#/')
    assert 'depuis ma dernière sauvegarde' in page.inner_text('#rappel-sauvegarde')


@test
def share_again_reminder(ctx, page, errors):
    """Rappel de transmettre à nouveau : seulement si le contenu change après la diffusion (adulte et ado, FR et EN)."""
    for opts, version, word in ((FR, 'adulte', 'Mon plan a changé'), (FR, 'ado', 'Mon plan a changé'), (EN, 'adulte', 'My plan has changed')):
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844}, accept_downloads=True)
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': version, 'difficultes': ['x'], 'transmis': [{'nom': 'Dr Martin <b>', 'lien': 'psychiatre'}]})
        assert p.locator('#rappel-diffusion').count() == 0, 'rien à signaler sans changement'
        for r in ROUTES[2:5] + ['#/']:
            p.goto(BASE + r)
            p.wait_for_timeout(100)
        assert p.locator('#rappel-diffusion').count() == 0, 'ouvrir une étape n’est pas un changement'
        p.goto(BASE + '#/etape/2')
        p.fill('#free-_', 'Insomnie')
        p.click('form.free button')
        p.goto(BASE + '#/')
        txt = p.inner_text('#rappel-diffusion')
        assert word in txt and 'Dr Martin <b>' in txt, txt
        p.click('[data-act=share-hide]')
        assert p.locator('#rappel-diffusion').count() == 0
        p.goto(BASE + '#/etape/2')
        p.fill('#free-_', 'Fatigue')
        p.click('form.free button')
        p.goto(BASE + '#/plan')
        p.click('[data-act=pdf-save]')
        p.check('input[value=none]')
        download(p, lambda: p.click('#modal button[value=ok]'))
        p.goto(BASE + '#/')
        assert p.is_visible('#rappel-diffusion'), 'un nouveau PDF ne clôt pas le rappel'
        p.click('[data-act=share-done]')
        assert p.locator('#rappel-diffusion').count() == 0
        p.wait_for_timeout(500)
        p.reload()
        assert p.locator('#rappel-diffusion').count() == 0
        c.close()


@test
def reminders_do_not_invalidate_signatures(ctx, page, errors):
    seed(page, {'version': 'adulte', 'difficultes': ['Angoisse'],
                'signature': {'signataires': [{'nom': 'Léa', 'sig': 'data:image/png;base64,iVBORw0KGgo=',
                                               'signedAt': '2026-10-21T10:00:00.000Z'}]}})
    download(page, lambda: page.click('[data-act=export]'))
    page.goto(BASE + '#/etape/13')
    assert page.locator('.sig-stale').count() == 0


@test
def update_keeps_other_sites_caches(ctx, page, errors):
    """Une mise à jour de Mon PCC ne doit pas effacer les pages hors connexion de Ma boussole (même adresse)."""
    page.goto(BASE)
    page.evaluate("""async () => {
        for (const k of ['mon-pcc-v0', 'mbb-audios', 'workbox-precache-v2-boussole']) await caches.open(k);
        await navigator.serviceWorker.register('sw.js');
    }""")
    for _ in range(50):
        keys = page.evaluate('caches.keys()')
        if 'mon-pcc-v0' not in keys:
            break
        page.wait_for_timeout(100)
    assert 'mon-pcc-v0' not in keys, 'l’ancienne version doit être supprimée'
    assert {'mbb-audios', 'workbox-precache-v2-boussole'} <= set(keys), keys


@test
def boussole_exercises(ctx, page, errors):
    """Un exercice de Ma boussole s'ajoute à la boîte à outils et s'ouvre dans la bonne langue (adulte et ado)."""
    for opts, version, ex, name, path in (
            (FR, 'adulte', 'body-scan', 'Scan corporel', 'body-scan/'), (EN, 'ado', 'body-scan', 'Body Scan', 'en/body-scan/'),
            (FR, 'ado', 'nature-sounds', 'Bruits blancs et sons de la nature', 'nature-sounds/'),
            (EN, 'adulte', 'nature-sounds', 'White Noise and Nature Sounds', 'en/nature-sounds/')):
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844}, service_workers='block')
        c.route('**/ma-boussole-bien-etre/**', lambda r: r.fulfill(content_type='text/html', body='<p>exercice</p>'))
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': version, 'difficultes': ['x']})
        p.goto(BASE + '#/boite-outils')
        p.click('[data-act=tb-exercises]')
        row = p.locator(f'.ex-row[data-ex={ex}]')
        assert name in row.inner_text(), row.inner_text()
        row.click()
        assert p.locator(f'.ex-row[data-ex={ex}]').get_attribute('aria-pressed') == 'true'
        p.click('#modal [data-x=close]')
        p.goto(BASE + '#/plan')
        p.goto(BASE + '#/boite-outils')
        p.locator(f'[data-act=exercise-open][data-ex={ex}]').click()
        src = p.locator('#exercise iframe').get_attribute('src')
        assert src.endswith('/ma-boussole-bien-etre/' + path), src
        c.close()


@test
def new_offline_sounds_are_announced(ctx, page, errors):
    """Nouveaux sons : signalés à qui avait préparé le mode hors connexion, téléchargés à la demande, masquables."""
    for opts, version, lang, title in ((FR, 'adulte', 'fr', 'Nouveautés dans les exercices'), (EN, 'ado', 'en', 'New in the exercises')):
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844}, service_workers='block')
        old = [f'audios/peaceful-visualization/{lang}/lieu{i // 7}/0{i % 7 + 1}.mp3' for i in range(63)]
        files = old + ['audios/nature-sounds/a.mp3', 'audios/nature-sounds/b.mp3']
        asked = []

        def boussole(r):
            asked.append(r.request.url)
            if r.request.url.endswith('.json'):
                r.fulfill(json={'files': files})
            else:
                r.fulfill(content_type='text/html', body='x')
        c.route('**/ma-boussole-bien-etre/**', boussole)
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': version, 'difficultes': ['x']})
        p.wait_for_timeout(300)
        assert p.locator('#nouveaux-sons').count() == 0 and not asked, 'rien à signaler, rien de demandé'
        put = """async (list) => { const c = await caches.open('mbb-audios');
            for (const f of list) await c.put(new URL('../ma-boussole-bien-etre/' + f, location.origin + location.pathname), new Response('x')); }"""
        # quelques sons écoutés en ligne : le mode hors connexion n'a pas été préparé
        p.evaluate(put, old[:20])
        p.reload()
        p.wait_for_timeout(300)
        assert p.locator('#nouveaux-sons').count() == 0
        # préparé avant l'ajout des nouveaux sons
        p.evaluate(put, old)
        p.reload()
        p.wait_for_selector('#nouveaux-sons')
        assert title in p.inner_text('#nouveaux-sons')
        assert not [u for u in asked if u.endswith('.mp3')], 'aucun téléchargement sans accord'
        p.click('[data-act=ex-news-hide]')
        wait_until(p, "!document.querySelector('#nouveaux-sons')")
        p.goto(BASE + '#/boite-outils')
        p.wait_for_timeout(300)
        assert p.locator('#nouveaux-sons').count() == 0
        # d'autres nouveautés : le message revient ; il peut aussi être réaffiché dans les Réglages
        files.append('audios/nature-sounds/c.mp3')
        p.reload()
        p.wait_for_selector('#nouveaux-sons')
        p.click('[data-act=ex-news-hide]')
        p.goto(BASE + '#/reglages')
        assert ('Nouveautés dans' if lang == 'fr' else 'New content') in p.inner_text('#avertissements')
        p.click('[data-act=warnings-reset]')
        p.goto(BASE + '#/boite-outils')
        p.wait_for_selector('#nouveaux-sons')
        # téléchargement demandé (service worker de Ma boussole simulé)
        p.evaluate("""() => { const scope = new URL('../ma-boussole-bien-etre/', location.origin + location.pathname).href;
            navigator.serviceWorker.getRegistration = async () => ({ active: {}, scope, update: async () => {} }); }""")
        p.click('#nouveaux-sons [data-act=ex-offline]')
        wait_until(p, "!document.querySelector('#nouveaux-sons')")
        assert sorted(u.rsplit('/', 1)[1] for u in asked if u.endswith('.mp3')) == ['a.mp3', 'b.mp3', 'c.mp3']
        assert p.evaluate("localStorage.getItem('monpcc.exOffline')") == lang
        c.close()


@test
def service_worker_leaves_boussole_alone(ctx, page, errors):
    """Mon PCC ne garde pas les fichiers de Ma boussole dans son propre cache (doublons, liste périmée)."""
    page.goto(BASE)
    page.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }")
    wait_until(page, '!!navigator.serviceWorker.controller')
    kept = page.evaluate("""async () => {
        await fetch('../ma-boussole-bien-etre/audios/offline-fr.json').catch(() => {});
        await fetch('README.md');
        await new Promise((r) => setTimeout(r, 300));
        const out = [];
        for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) out.push(r.url);
        return out; }""")
    assert any(u.endswith('README.md') for u in kept), 'le service worker doit être actif'
    assert not [u for u in kept if 'ma-boussole' in u], kept


def serve_site(c, moved=True):
    """Sert le dépôt local aux deux adresses publiques, avec le changement d'adresse activé."""
    import mimetypes, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def handle(route):
        path = route.request.url.split('#')[0].split('?')[0].split('.github.io/mon-pcc/', 1)[-1] or 'index.html'
        file = os.path.join(root, path)
        if not os.path.isfile(file):
            return route.fulfill(status=404, body='')
        body = open(file, 'rb').read()
        if path == 'js/move.js' and moved:
            import re
            body = re.sub(rb'MOVED = (false|true)', b'MOVED = true', body)
        route.fulfill(body=body, content_type=mimetypes.guess_type(file)[0] or 'text/plain')
    c.route('https://*.github.io/mon-pcc/**', handle)


OLD, NEW = 'https://rodtrip2.github.io/mon-pcc/', 'https://mes-reperes.github.io/mon-pcc/'


def move_context(ctx, errors, opts=FR, **kw):
    c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844}, service_workers='block', accept_downloads=True, **kw)
    serve_site(c)
    p = c.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    return c, p


def put_plan(p, data):
    p.goto(OLD + '#/demenagement')
    p.evaluate('p => localStorage.setItem("monpcc.v1", p)', json.dumps({'plan': {
        'version': 1, 'updated': '2026-10-20T10:00:00.000Z', 'contentUpdated': '2026-10-20T10:00:00.000Z', 'data': data}}))
    p.goto('about:blank')
    p.goto(OLD)


@test
def old_address_redirects_without_plan(ctx, page, errors):
    c, p = move_context(ctx, errors)
    p.goto(OLD + '#/crise')
    p.wait_for_url(NEW + '#/crise')
    put_plan(p, {'version': 'adulte', 'difficultes': ['x']})
    p.wait_for_timeout(500)
    assert p.url.startswith(OLD), 'jamais de redirection quand un plan existe'
    assert p.is_visible('#demenagement-info')
    p.goto(OLD + '#/crise')
    assert p.url.startswith(OLD), 'l’écran de crise reste accessible'
    c.close()


@test
def plan_moves_to_new_address(ctx, page, errors):
    """Transfert direct (FR/EN, adulte/ado) : plan nettoyé, fichiers compris, ancienne copie gardée puis effaçable."""
    for opts, version in ((FR, 'adulte'), (EN, 'ado')):
        c, p = move_context(ctx, errors, opts)
        put_plan(p, {'version': version, 'difficultes': ['Angoisse'], 'boiteOutils': [
            {'kind': 'lien', 'url': 'javascript:alert(1)', 'title': 'piège'}, {'kind': 'audio', 'file': 'm1', 'title': 'Mer'}]})
        p.evaluate("import('./js/media.js').then(m => m.put(new Blob(['abc'], { type: 'audio/mpeg' }), 'm1'))")
        p.click('#demenagement-info a')
        with c.expect_page() as pop:
            p.click('[data-act=move-send]')
        n = pop.value
        n.on('pageerror', lambda e: errors.append(str(e)))
        n.click('[data-act=move-accept]')
        n.wait_for_selector('.progress-card')
        n.goto(NEW + '#/plan')
        assert 'Angoisse' in n.inner_text('.doc')
        got = n.evaluate('JSON.parse(localStorage.getItem("monpcc.v1")).plan.data.boiteOutils')
        assert [i['kind'] for i in got] == ['audio'], got
        assert n.evaluate("import('./js/media.js').then(m => m.get('m1')).then(b => b.text())") == 'abc'
        p.wait_for_url(OLD + '#/moved')
        assert p.evaluate('!!localStorage.getItem("monpcc.v1")'), 'l’ancienne copie reste'
        p.goto(OLD + '#/')
        p.click('[data-act=wipe]')
        p.click('#modal button[value=ok]')
        p.wait_for_timeout(300)
        p.goto('about:blank')
        p.goto(OLD)
        p.wait_for_url(NEW + '*')
        c.close()


@test
def protected_plan_moves_encrypted(ctx, page, errors):
    c, p = move_context(ctx, errors)
    put_plan(p, {'version': 'adulte', 'difficultes': ['Angoisse']})
    p.evaluate("""async () => { const s = await import('./js/storage.js'); await s.protect(s.loadPlain(), 'secret12'); }""")
    p.goto('about:blank')
    p.goto(OLD + '#/demenagement')
    with c.expect_page() as pop:
        p.click('[data-act=move-send]')
    n = pop.value
    n.click('[data-act=move-accept]')
    n.wait_for_url(NEW + '#/')
    n.wait_for_selector('input[name=code]')
    assert 'Angoisse' not in n.evaluate('localStorage.getItem("monpcc.v1")')
    n.fill('input[name=code]', 'secret12')
    n.press('input[name=code]', 'Enter')
    n.wait_for_selector('.progress-card')
    assert n.evaluate('localStorage.getItem("monpcc.aNettoyer")') is None
    n.goto(NEW + '#/plan')
    assert 'Angoisse' in n.inner_text('.doc')
    c.close()


@test
def move_is_off_elsewhere(ctx, page, errors):
    """Aucun effet hors de l'ancienne adresse."""
    c, p = move_context(ctx, errors)
    p.goto(NEW)
    p.click('[data-act=start][data-v=adulte]')
    assert p.url.startswith(NEW) and p.locator('#demenagement-info').count() == 0
    p.goto(NEW + '#/recevoir')
    assert 'sauvegarde' in p.inner_text('#app')
    c.close()


LOW_CONTRAST = """() => {
  const rgb = (c) => (c.match(/[\\d.]+/g) || []).map(Number);
  const lum = (c) => { const [r, g, b] = c.slice(0, 3).map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const out = [];
  for (const e of document.querySelectorAll('body *')) {
    const text = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data).join('').trim();
    const s = getComputedStyle(e);
    if (!/[\\p{L}\\d]/u.test(text) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || e.closest('[disabled], .sr-only, .skip')) continue;
    let bg = null;
    for (let a = e; a && !bg; a = a.parentElement) {
      const st = getComputedStyle(a); const c = rgb(st.backgroundColor);
      if (st.backgroundImage !== 'none' || Number(st.opacity) < 1 || (c.length === 4 && c[3] > 0 && c[3] < 1) || st.backgroundColor.startsWith('color')) { bg = 'inconnu'; break; }
      if (c.length === 3) bg = c;
    }
    if (!bg || bg === 'inconnu') continue;
    const [x, y] = [lum(rgb(s.color)), lum(bg)].sort((a, b) => b - a);
    const size = parseFloat(s.fontSize); const big = size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700);
    const ratio = (x + .05) / (y + .05);
    if (ratio < (big ? 3 : 4.5)) out.push(`${e.className || e.tagName} « ${text.slice(0, 30)} » ${ratio.toFixed(2)}`);
  }
  return [...new Set(out)];
}"""


@test
def texts_are_readable_in_light_and_dark(ctx, page, errors):
    """Contraste des textes, en clair et en sombre, adulte et ado."""
    for scheme in ('light', 'dark'):
        for version in ('adulte', 'ado'):
            c = ctx.browser.new_context(**FR, viewport={'width': 390, 'height': 844}, color_scheme=scheme)
            p = c.new_page()
            seed(p, {'version': version, 'difficultes': ['Angoisse'], 'strategies': {'moi': ['Je marche']},
                     'boiteOutils': [{'kind': 'citation', 'title': 'x', 'text': 'y'}]})
            for r in ROUTES + ['#/ecran-verrouille', '#/prevenir']:
                p.goto(BASE + r)
                p.wait_for_timeout(150)
                p.evaluate("document.querySelectorAll('details').forEach((d) => { d.open = true; })")
                low = p.evaluate(LOW_CONTRAST)
                assert not low, f'{scheme} {version} {r} : {low[:4]}'
            c.close()


@test
def theme_can_be_chosen(ctx, page, errors):
    """Thème de l'appareil par défaut, ou choix des Réglages, gardé et suivi par les exercices de Ma boussole."""
    shown = "document.documentElement.dataset.theme + ' ' + getComputedStyle(document.body).backgroundColor"
    look = {'light': 'light rgb(246, 244, 239)', 'dark': 'dark rgb(19, 26, 26)'}
    for opts, version, scheme, labels in ((FR, 'adulte', 'light', ('Comme mon appareil', 'Clair', 'Sombre')),
                                          (EN, 'ado', 'dark', ('Same as my device', 'Light', 'Dark'))):
        other = 'dark' if scheme == 'light' else 'light'
        c = ctx.browser.new_context(**opts, viewport={'width': 390, 'height': 844}, color_scheme=scheme, service_workers='block')
        c.route('**/ma-boussole-bien-etre/**', lambda r: r.fulfill(content_type='text/html', body='<h1>Exercice</h1>'))
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        seed(p, {'version': version, 'boiteOutils': [{'kind': 'exercice', 'ex': 'grounding'}]})

        def frame_name():
            p.goto(BASE + '#/boite-outils')
            p.click('[data-act=exercise-open]')
            name = p.locator('.xp-frame').get_attribute('name')
            p.click('[data-xp=close]')
            return name

        p.goto(BASE + '#/reglages')
        assert [t.strip() for t in p.locator('#theme label').all_inner_texts()] == list(labels)
        assert p.is_checked('#theme input[value=""]') and p.evaluate(shown) == look[scheme]
        p.emulate_media(color_scheme=other)
        wait_until(p, f"{shown} === '{look[other]}'")
        p.emulate_media(color_scheme=scheme)
        assert frame_name() is None, "sans choix, l'exercice suit l'appareil"
        p.goto(BASE + '#/reglages')
        p.check(f'#theme input[value={other}]')
        assert p.evaluate(shown) == look[other], 'choix appliqué aussitôt'
        p.reload()
        assert p.is_checked(f'#theme input[value={other}]') and p.evaluate(shown) == look[other], 'choix gardé'
        p.emulate_media(media='print')
        assert p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--ink').trim()") == '#1d2a2c', 'impression claire'
        p.emulate_media(media='screen')
        assert frame_name() == f'theme-{other}'
        p.goto(BASE + '#/reglages')
        p.check('#theme input[value=""]')
        assert p.evaluate(shown) == look[scheme] and p.evaluate("localStorage.getItem('monpcc.theme')") is None
        c.close()


def main():
    failed = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for fn in TESTS:
            errors = []
            ctx = browser.new_context(**FR, viewport={'width': 390, 'height': 844}, accept_downloads=True)
            page = ctx.new_page()
            page.on('pageerror', lambda e, errors=errors: errors.append(str(e)))
            try:
                fn(ctx, page, errors)
                if errors:
                    raise AssertionError('erreurs JavaScript : ' + '; '.join(errors))
                print(f'✓ {fn.__name__}')
            except Exception as exc:
                failed += 1
                print(f'✗ {fn.__name__}')
                traceback.print_exc()
                # Annotation lisible dans le résumé GitHub Actions
                print(f'::error title={fn.__name__}::{type(exc).__name__}: {str(exc)[:300]}'.replace('\n', ' '))
            finally:
                ctx.close()
        browser.close()
    print(f'{len(TESTS) - failed}/{len(TESTS)} tests réussis')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
