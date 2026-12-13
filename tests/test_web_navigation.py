from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
APP = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
STYLE = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


class ElementIds(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(value for name, value in attrs if name == "id")


class WebNavigationTest(unittest.TestCase):
    def test_home_and_professional_evidence_are_separate_layers(self):
        self.assertIn('app.querySelector(".global-section")?.remove()', APP)
        self.assertIn('app.querySelectorAll(expertSelectors).forEach(section => section.remove())', APP)
        self.assertIn('방법론과 한계 전체 보기', APP)
        self.assertIn('${professionalEvidenceHtml}</section>', APP)

    def test_global_data_has_its_own_view(self):
        self.assertIn('requestedView === "global"', APP)
        self.assertIn('section.classList.contains("global-section")', APP)

    def test_validation_numbering_and_long_context_are_normalized(self):
        self.assertIn('number.textContent = `06${String.fromCharCode(65 + index)}`', APP)
        self.assertIn('setAttribute("data-validation-step", "04")', APP)
        self.assertIn('setAttribute("data-validation-step", "05")', APP)
        self.assertIn('setAttribute("data-validation-step", "06")', APP)
        self.assertIn('details.className = "validation-details"', APP)
        self.assertIn("HUMAN-IN-THE-LOOP · SMART FACTORY FIT / 04–05", APP)
        self.assertNotIn('class="integration-section"', APP)
        self.assertNotIn('combined.className = "operations-combined"', APP)

    def test_section_numbers_share_one_visual_language(self):
        self.assertIn("[data-section]:before{content:attr(data-section)", STYLE)
        self.assertIn("[data-validation-step]:before{content:attr(data-validation-step)", STYLE)
        self.assertIn("font-size:32px", STYLE)
        self.assertIn(".field-effect-section .validation-grid article>b{font-size:16px", STYLE)

    def test_removed_visuals_leave_no_dead_css(self):
        for selector in ("wafer-stage", "wafer-grid", "wafer-scan", "wafer-node", "orbit-a", "orbit-b", "orbit-c", "integration-section", "integration-flow", "operations-combined"):
            with self.subTest(selector=selector):
                self.assertNotIn(selector, STYLE)
        for animation in ("float", "scan", "sheen", "pulse"):
            with self.subTest(animation=animation):
                self.assertNotIn(f"@keyframes {animation}", STYLE)
        self.assertEqual(STYLE.count(":root{"), 1)

    def test_navigation_routes_are_implemented(self):
        nav_routes = re.findall(r'<a href="#([^"]+)" data-route="([^"]+)">', INDEX)
        self.assertEqual(
            nav_routes,
            [("summary", "summary"), ("overview", "overview"), ("risks", "risks"), ("limitations", "limitations"), ("global", "global")],
        )
        for route, _ in nav_routes:
            with self.subTest(route=route):
                self.assertIn(f'hash === "{route}"', APP)

    def test_direct_section_routes_scroll_after_render(self):
        self.assertIn("window.setTimeout(() =>", APP)
        self.assertIn("}, 50)", APP)
        self.assertIn('hash === "result"', APP)
        self.assertIn('hash === "global"', APP)
        self.assertIn('scrollIntoView({ behavior: "auto", block: "start" })', APP)
        self.assertNotIn('document.querySelector("#result")?.removeAttribute("id")', APP)
        self.assertIn("openDetailsForHash('#' + hash)", APP)

    def test_navigation_exposes_active_page(self):
        self.assertIn('link.setAttribute("aria-current", "page")', APP)
        self.assertIn('nav a[aria-current="page"]', STYLE)

    def test_queue_rows_are_keyboard_operable(self):
        self.assertIn('tabindex="0" role="link"', APP)
        self.assertIn('event.key === "Enter" || event.key === " "', APP)
        self.assertIn("encodeURIComponent(row.dataset.id)", APP)

    def test_mobile_does_not_hide_navigation_items(self):
        self.assertNotIn("nav a:nth-child(2){display:none}", STYLE)
        self.assertIn("grid-template-columns:repeat(4,1fr)", STYLE)

    def test_runtime_assets_and_data_files_exist(self):
        paths = set(re.findall(r'(?:fetch|src=)[(\"]([/][^\"\')]+)', APP))
        paths.update(re.findall(r'(?:href|src)="(/[^"]+)"', INDEX))
        for path in paths:
            with self.subTest(path=path):
                url = urlsplit(path)
                target = ROOT / "web" / unquote(url.path).lstrip("/")
                if url.path.endswith("/"):
                    target /= "index.html"
                self.assertTrue(target.is_file(), f"missing web asset: {path}")
                if url.fragment and target.suffix == ".html":
                    parser = ElementIds()
                    parser.feed(target.read_text(encoding="utf-8"))
                    self.assertIn(unquote(url.fragment), parser.ids, f"missing section: {path}")


if __name__ == "__main__":
    unittest.main()
