"""Rebuild the fictional case files. Each page has a separately citable clause."""

from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

out = Path(__file__).resolve().parents[1] / "sample_documents"
out.mkdir(exist_ok=True)
documents = {
    "Project_Proposal": [
        (
            "Launch objectives",
            "The storefront will serve retail customers in Egypt. The product catalog and shopping cart are included. Visitors can browse collections before signing in.",
            "The merchandising team supplies approved photographs, product descriptions and inventory references. Vertex supplies a responsive storefront with a reusable product detail layout.",
        ),
        (
            "Delivery timeline",
            "Delivery is due within 30 working days from kickoff. Kickoff occurs when the deposit clears and the product data is received.",
            "The team presents the storefront prototype first. A checkout walkthrough follows the design review. The client nominates one decision maker to consolidate feedback.",
        ),
        (
            "Post-launch maintenance",
            "The included maintenance period is 60 days from production launch. It covers reproducible defects in the accepted release.",
            "The client reports defects through the support inbox with a screenshot and reproduction steps. Content changes and additional features require a separate agreement.",
        ),
    ],
    "Service_Contract": [
        (
            "Commercial terms",
            "The total project cost is 50,000 EGP. Payment milestones are 40% at signing, 30% on prototype approval and 30% at handover.",
            "The fee applies to the web storefront described in the technical requirements. Optional services require written authorization before work starts. Invoices are payable by bank transfer.",
        ),
        (
            "Delivery timeline",
            "Delivery is due within 45 working days from kickoff. Kickoff occurs when the deposit clears and the product data is received.",
            "Acceptance requires a working checkout on the staging site, successful test orders and handover of the agreed administrator credentials. Both parties record sign-off in writing.",
        ),
        (
            "Maintenance and revisions",
            "The included maintenance period is 30 days from production launch. Two design revisions are included. Additional revisions require a change order.",
            "Each revision is one consolidated set of comments on the prototype. Maintenance covers reproducible defects in the accepted release. New business requirements are quoted separately.",
        ),
        (
            "Explicit exclusions",
            "WhatsApp chatbot integration and native mobile application development are explicitly excluded from the original project scope. Advanced analytics dashboard functionality is excluded.",
            "A mobile-friendly web layout is distinct from an installable Android or iOS app. Third-party subscription fees and advertising campaigns are also excluded.",
        ),
    ],
    "Technical_Requirements": [
        (
            "Storefront and catalog",
            "The product catalog includes category filters, text search and product details. The shopping cart supports quantity updates and item removal.",
            "An out-of-stock product must remain visible with checkout disabled. Product images must include a text alternative supplied by the client. Inventory changes are checked again at checkout.",
        ),
        (
            "Checkout and payments",
            "Cash on delivery and one online payment gateway are included. Any second or additional payment gateway is outside the base scope.",
            "The checkout collects a delivery address and a contact number. Order confirmation is shown after a successful transaction. Failed payments must allow a retry without creating duplicate orders.",
        ),
        (
            "Administrator dashboard",
            "A basic admin dashboard is included for product editing and order tracking. Advanced analytics and sales forecasting are excluded from the dashboard.",
            "Store managers can filter orders by status and update fulfillment information. Customer accounts cannot access these controls. The client provides a list of authorized managers.",
        ),
    ],
    "Pricing_and_Addons": [
        (
            "Messaging integration",
            "The optional WhatsApp chatbot costs 9,000 EGP. This add-on is excluded from the base package. The quoted fee covers an order status lookup flow.",
            "The merchant supplies an approved messaging account and message templates. Platform usage fees are paid directly to the provider. Work begins after written change approval.",
        ),
        (
            "Extra payment providers",
            "Each additional payment gateway costs 3,000 EGP beyond the first included gateway. The customer must provide a provider sandbox account.",
            "The integration includes a successful payment test, a failed payment test and a retry test. Transaction processing fees are billed separately by the selected provider.",
        ),
        (
            "Design changes",
            "Each additional design revision costs 1,500 EGP after the two included rounds. The fee covers changes to existing prototype screens.",
            "A new checkout flow or a new screen requires a separate quote. The client submits a single consolidated feedback list for each revision round.",
        ),
    ],
}
for name, pages in documents.items():
    c = canvas.Canvas(str(out / (name + ".pdf")), pagesize=(595, 842))
    c.setTitle(name.replace("_", " "))
    for i, (title, clause, detail) in enumerate(pages, 1):

        def label(x, y, s, size=11, color="#15294a", bold=False):
            c.setFillColor(color)
            c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
            c.drawString(x, y, s)

        label(48, 781, "VERTEX   /   DIGITAL SOLUTIONS", 11, "#5548bf", True)
        label(426, 781, "NOVAMART RETAIL", 10)
        label(48, 695, name.replace("_", " "), 29, bold=True)
        label(
            48,
            659,
            "NovaMart E-Commerce Platform    /    NM-042    /    " + str(i).zfill(2),
            12,
        )
        c.setFillColor("#edf0ff")
        c.roundRect(44, 425, 507, 177, 10, fill=1, stroke=0)
        label(62, 565, title, 18, "#4639a7", True)
        for j, line in enumerate(simpleSplit(clause, "Helvetica", 13, 462)):
            label(62, 528 - 21 * j, line, 13)
        label(48, 367, "Implementation notes", 15, bold=True)
        for j, line in enumerate(simpleSplit(detail, "Helvetica", 12, 485)):
            label(48, 332 - 20 * j, line, 12)
        c.setStrokeColor("#b8c4db")
        c.line(48, 85, 547, 85)
        label(48, 60, "Fictional case study    /    ScopeGuard AI", 10)
        label(470, 60, f"Page {i} of {len(pages)}", 10)
        c.showPage()
    c.save()
