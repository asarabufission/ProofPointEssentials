from pathlib import Path
from typing import Any
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from app.core.config import settings
from app.core.exceptions import LoginError, NavigationError, ScrapeError
from app.core.logger import logger
from app.utils.helpers import safe_int, now_file_suffix


class ProofpointSyncService:
    def __init__(self, credentials: dict | None = None) -> None:
        """
        Credentials can be supplied two ways:
        1. Via the `credentials` dict (MSP Guardian / adapter path) — keys match
           the blueprint credential_schema: PROOFPOINT_BASE_URL, PROOFPOINT_LOGIN_URL,
           PROOFPOINT_EMAIL, PROOFPOINT_PASSWORD, PROOFPOINT_E_ID.
        2. Via .env (local dev / standalone run) — falls back to settings values
           when a key is absent from the dict.
        """
        creds = credentials or {}
        self.base_url  = creds.get("PROOFPOINT_BASE_URL")  or settings.PROOFPOINT_BASE_URL
        self.login_url = creds.get("PROOFPOINT_LOGIN_URL") or settings.PROOFPOINT_LOGIN_URL
        self.email     = creds.get("PROOFPOINT_EMAIL")     or settings.PROOFPOINT_EMAIL
        self.password  = creds.get("PROOFPOINT_PASSWORD")  or settings.PROOFPOINT_PASSWORD
        self.e_id      = creds.get("PROOFPOINT_E_ID")      or settings.PROOFPOINT_E_ID
        self.timeout   = settings.PLAYWRIGHT_TIMEOUT_MS
        self.download_dir = settings.download_path

    def run(self, e_id: int | None = None) -> dict[str, Any]:
        e_id = e_id or self.e_id
        logger.info("Starting Proofpoint sync job", e_id=e_id)

        with sync_playwright() as p:
            browser = None
            context = None
            page = None

            try:
                browser = p.chromium.launch(
                    headless=settings.HEADLESS,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--start-maximized",
                    ],
                )
                context = browser.new_context(
                    accept_downloads=True,
                    viewport={"width": 1600, "height": 1000},
                )
                page = context.new_page()
                page.set_default_timeout(self.timeout)

                self._login(page)
                self._close_eula_if_present(page)

                csv_path = self._download_csv(page, e_id)
                scraped = self._scrape_licenses(page, e_id)

                result = {
                    "csv_file": str(csv_path),
                    "user_licenses": scraped["user_licenses"],
                    "products": scraped["products"],
                }

                logger.info("Proofpoint sync job completed", e_id=e_id, csv_file=str(csv_path))
                return result

            finally:
                try:
                    if page:
                        page.close()
                except Exception:
                    pass
                try:
                    if context:
                        context.close()
                except Exception:
                    pass
                try:
                    if browser:
                        browser.close()
                except Exception:
                    pass

    def _login(self, page) -> None:
        logger.info("Navigating to login page", url=self.login_url)

        try:
            page.goto(self.login_url, wait_until="domcontentloaded")

            email_field = page.locator("input[placeholder*='Email'], input[type='text']").first
            email_field.wait_for(state="visible")
            email_field.fill(self.email)

            sign_in_btn = page.locator("button:has-text('Sign In'), input[type='submit']").first
            sign_in_btn.click()

            logger.info("Email submitted")

            password_field = page.locator("input[type='password']").first
            password_field.wait_for(state="visible")
            password_field.fill(self.password)

            sign_in_btn2 = page.locator("button:has-text('Sign In'), input[type='submit']").first
            sign_in_btn2.click()

            # Proofpoint keeps background requests alive; networkidle often never fires.
            try:
                page.wait_for_function(
                    "() => !window.location.href.toLowerCase().includes('login.php')",
                    timeout=self.timeout,
                )
            except PlaywrightTimeoutError:
                pass
            page.wait_for_load_state("domcontentloaded")
            logger.info("Password submitted", url=page.url)

            if "login.php" in page.url.lower():
                raise LoginError("Login seems unsuccessful; still on login page")

        except PlaywrightTimeoutError as ex:
            logger.exception("Timeout during login", error=str(ex))
            raise LoginError(f"Timeout during login: {ex}") from ex
        except Exception as ex:
            logger.exception("Login failed", error=str(ex))
            raise LoginError(f"Login failed: {ex}") from ex

    def _close_eula_if_present(self, page) -> None:
        try:
            eula_heading = page.locator("text=Proofpoint Essentials EULA")
            if eula_heading.count() > 0 and eula_heading.first.is_visible():
                logger.info("EULA popup detected")
                close_btn = page.locator("button:has-text('Close'), a:has-text('Close'), input[value='Close']")
                if close_btn.count() > 0:
                    close_btn.first.click()
                    page.wait_for_timeout(1000)
                    logger.info("EULA popup closed")
        except Exception as ex:
            logger.warning("EULA close attempt skipped", error=str(ex))

    def _download_csv(self, page, e_id: int) -> Path:
        export_url = (
            f"{self.base_url}/index01.php"
            f"?mod_id=10&e_id={e_id}&mod_option=accounts"
            f"&do_this=csv_export&mod_only=1&fa=csv"
        )

        logger.info("Triggering CSV download", url=export_url)

        try:
            # 🔥 CRITICAL FIX: don't rely on goto success
            with page.expect_download(timeout=self.timeout) as download_info:
                page.evaluate(f"""
                    () => {{
                        window.location.href = "{export_url}";
                    }}
                """)

            download = download_info.value

            filename = f"proofpoint_users_{e_id}_{now_file_suffix()}.csv"
            destination = self.download_dir / filename

            download.save_as(str(destination))

            logger.info("CSV downloaded successfully", file=str(destination))
            return destination

        except Exception as ex:
            logger.exception("CSV download failed", error=str(ex))
        raise NavigationError(f"CSV download failed: {ex}") from ex

    def _scrape_licenses(self, page, e_id: int) -> dict[str, Any]:
        url = f"{self.base_url}/i/{e_id}/settings/licenses"
        logger.info("Navigating to licenses page", url=url)

        try:
            page.goto(url, wait_until="networkidle")
            self._close_eula_if_present(page)

            html = page.content()
            user_licenses = self._parse_user_licenses(html)
            products = self._parse_products(page)

            return {
                "user_licenses": {"e_id": e_id, **user_licenses},
                "products": [{"e_id": e_id, **p} for p in products]
            }

        except Exception as ex:
            logger.exception("Licenses scraping failed", error=str(ex))
            raise ScrapeError(f"Licenses scraping failed: {ex}") from ex

    def _parse_user_licenses(self, html: str) -> dict[str, Any]:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text("\n", strip=True)
        lines = [line.strip() for line in text.splitlines() if line.strip()]

        result = {
            "licenses_count": None,
            "active_billed_count": None,
            "inactive_count": None,
        }

        for i, line in enumerate(lines):
            low = line.lower()
            if line == "Licenses" and i > 0:
                result["licenses_count"] = safe_int(lines[i - 1])
            elif "active (billed)" in low and i > 0:
                result["active_billed_count"] = safe_int(lines[i - 1])
            elif low == "inactive" and i > 0:
                result["inactive_count"] = safe_int(lines[i - 1])

        logger.info("Parsed user licenses", result=result)
        return result

    def _parse_products(self, page) -> list[dict[str, Any]]:
        products = page.evaluate("""
        () => {
            const rows = Array.from(document.querySelectorAll("table tbody tr"));
            const items = [];

            for (const row of rows) {
                const tds = Array.from(row.querySelectorAll("td"));
                if (tds.length < 4) continue;

                const product_name = tds[0]?.innerText?.trim() || null;
                const description = tds[1]?.innerText?.trim() || null;
                const status = tds[2]?.innerText?.trim() || null;
                const infoText = tds[3]?.innerText?.trim() || "";

                let packageValue = null;
                let startDate = null;

                const lines = infoText.split("\\n").map(x => x.trim()).filter(Boolean);

                for (let i = 0; i < lines.length; i++) {
                    if (lines[i].toLowerCase() === "package" && lines[i + 1]) {
                        packageValue = lines[i + 1];
                    }
                    if (lines[i].toLowerCase() === "start date" && lines[i + 1]) {
                        startDate = lines[i + 1];
                    }
                }

                if (product_name) {
                    items.push({
                        product_name,
                        description,
                        status,
                        package: packageValue,
                        start_date: startDate
                    });
                }
            }

            return items;
        }
        """)

        logger.info("Parsed products", count=len(products))
        return products