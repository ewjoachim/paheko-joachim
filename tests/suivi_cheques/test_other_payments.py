"""The homepage also lists the till payments of a method that is not a cheque
(PayAsso, Chèques Vacances…): by payment date, with a total and an export, and an
entry point to report a refused instalment."""

from playwright.sync_api import Page, expect


def payasso_view(page: Page, module_url, period: str = "all"):
    page.goto(f"{module_url}/index.html", wait_until="domcontentloaded")
    page.get_by_role("link", name="PayAsso").click()
    page.wait_for_load_state("domcontentloaded")
    if period != "all":
        page.goto(page.url.split("&")[0] + f"&period={period}", wait_until="domcontentloaded")


def test_lists_the_payments_of_a_method_with_their_total(
    admin_page: Page, module_url, reseed, seed, instalment_payment
):
    reseed()
    instalment_payment(seed["camille_id"], 45000)
    instalment_payment(seed["camille_id"], 30000)
    payasso_view(admin_page, module_url)

    rows = admin_page.locator("#payments tbody tr")
    expect(rows).to_have_count(2)
    expect(rows.first).to_contain_text("Camille Martin")
    expect(admin_page.locator("p.help", has_text="paiement(s) PayAsso")).to_contain_text("750,00 €")
    expect(admin_page.locator("nav.periods")).to_contain_text("09/2026")
    expect(admin_page.locator("#cheques")).to_have_count(0)


def test_a_month_narrows_the_list(admin_page: Page, module_url, reseed, seed, instalment_payment):
    reseed()
    instalment_payment(seed["camille_id"], 45000)
    payasso_view(admin_page, module_url, "2026-10")
    expect(admin_page.locator("#payments tbody")).to_contain_text("Aucun paiement")


def test_refused_instalment_from_the_list(admin_page: Page, module_url, reseed, seed, instalment_payment):
    reseed()
    pid = instalment_payment(seed["camille_id"], 45000)
    payasso_view(admin_page, module_url)
    admin_page.locator("#payments tbody tr").get_by_role("link", name="Échéance refusée").click()
    admin_page.wait_for_load_state("domcontentloaded")

    assert admin_page.eval_on_selector('select[name="payment"]', "el => el.value") == str(pid)
    admin_page.fill('input[name="amount"]', "45,00")
    admin_page.fill('input[name="reason"]', "Échéance 1/10")
    admin_page.get_by_role("button", name="Enregistrer").click()
    admin_page.wait_for_load_state("domcontentloaded")

    payasso_view(admin_page, module_url)
    expect(admin_page.locator("#payments tbody tr")).to_contain_text("Échéance refusée")


def test_the_cheque_view_is_unchanged_by_default(admin_page: Page, module_url, reseed):
    reseed()
    admin_page.goto(f"{module_url}/index.html?period=2026-07&state=all", wait_until="domcontentloaded")
    expect(admin_page.locator("#cheques")).to_have_count(1)
    expect(admin_page.locator("#payments")).to_have_count(0)


def test_export_of_a_method(admin_page: Page, module_url, reseed, seed, instalment_payment):
    reseed()
    instalment_payment(seed["camille_id"], 45000)
    payasso_view(admin_page, module_url)
    method = admin_page.url.split("method=")[1].split("&")[0]
    response = admin_page.request.get(f"{module_url}/export.html?method={method}&format=csv")
    assert response.ok
    body = response.text()
    assert "Camille Martin" in body and "450" in body, body[:300]
