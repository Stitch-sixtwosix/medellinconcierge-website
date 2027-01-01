# Fees page (/property-management-fees-medellin/, /es/tarifas-administracion-de-propiedades-medellin/).
# Answer-first page for "how much does property management / Airbnb management cost in Medellín".
# Only facts already on the site (plans section, FAQ) plus one cited source (IVA general rate).
# Fees must match the plans section of index.html exactly. Built by build.py, section 4h.

IVA_SOURCE = 'https://actualicese.com/estatutotributario/468-2/'
# Dec 17 2026: Ley 675 de 2001 (propiedad horizontal; owners pay the expensas comunes), same copy the site already cites.
LEY_675_SOURCE = 'https://www.cancilleria.gov.co/sites/default/files/Normograma/docs/pdf/ley_0675_2001.pdf'
# Dec 16 2026 (backlog G5): published references for administering a traditional residential lease in Colombia.
# Opened from the Mac on 16 Dec 2026 (office report mc-2026-12-16-build); quotes as filed there.
TRAD_SRC_1 = 'https://www.ciencuadras.com/blog/guia-para-arrendar-inmuebles/como-arrendar-un-apartamento-por-inmobiliaria'  # 4 Feb 2021: 'El promedio es del 8% + IVA sobre el valor del canon de arrendamiento'
TRAD_SRC_2 = 'https://www.metrocuadrado.com/noticias/guia-de-compra-y-venta/cual-es-el-valor-de-la-comision-por-venta-o-arriendo-de-inmueble-303'  # updated 15 Dec 2026: '10%+IVA se cobra por el mandato de administración de inmuebles en arriendo'

# Jan 1 2027 (Lupa, GEO/AEO freshness): title/H1 year to 2027 and our own fee statements dated January 2027
# (fees as on the home page). IVA, regulation and market-reference dates left at Dec 2026 until rechecked.
FEES = {
 'en': dict(
  slug='property-management-fees-medellin', home='Home', crumb='Fees',
  title='Property Management Fees in Medellín (2027)',
  desc='What property management costs in Medellín: 12% + IVA for long stays and 17% + IVA for short stays on Basic, 15% and 20% on Premium. No upfront fees.',
  h1='Property management fees in Medellín (2027): what owners pay',
  lead='<p>How much does property management cost in Medellín? At Medellín Concierge, {RATING}, it is a commission on rental income plus IVA, with no upfront fees: <strong>12% for long stays</strong> (30+ nights) and <strong>17% for short stays</strong> (Airbnb) on the <strong>Basic</strong> plan, or <strong>15% and 20%</strong> on <strong>Premium</strong>, which also pays your property bills.</p>',
  sections=[
   ('How much does property management cost in Medellín?', '''<p><strong>With Medellín Concierge, property management in Medellín costs 12% to 20% of rental income plus IVA, depending on the plan and the length of stay, with nothing to pay up front (as of January 2027).</strong></p>
      <table>
        <thead><tr><th></th><th>Long stays (30+ nights)</th><th>Short stays</th></tr></thead>
        <tbody>
          <tr><th>Basic</th><td>12% + IVA</td><td>17% + IVA</td></tr>
          <tr><th>Premium</th><td>15% + IVA</td><td>20% + IVA</td></tr>
        </tbody>
      </table>
      <p>The percentages are commissions on rental income. They do not include IVA (Colombian VAT), which is added to the commission. There is no setup fee and nothing to pay up front: we earn only when your property earns.</p>'''),
   ('What does the management fee include?', '''<p><strong>Both plans include listing and dynamic pricing, 24/7 guest support, cleaning and maintenance, RNT, SIRE and TRA registrations, emergency support and a monthly payout; Premium also pays your property taxes, HOA fees, utilities and internet and adds a monthly accounting report.</strong></p>
      <table>
        <thead><tr><th></th><th>Basic</th><th>Premium</th></tr></thead>
        <tbody>
          <tr><th>Listing on Airbnb, Booking.com, Expedia and VRBO, with dynamic pricing and synced calendars</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>24/7 guest support, check-ins and check-outs</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>Cleaning and maintenance, coordinated and supervised</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>RNT, SIRE and TRA registrations and reporting</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>Emergency support</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>Monthly payout within the first 5 business days, with GAAP statements in your owner portal</th><td>Yes</td><td>Yes</td></tr>
          <tr><th>We pay your property taxes, HOA fees, utilities and internet</th><td>No</td><td>Yes</td></tr>
          <tr><th>Monthly accounting report</th><td>No</td><td>Yes</td></tr>
        </tbody>
      </table>
      <p>Prefer to keep cleaning and maintenance yourself? Ask about channel management only: we give live support across the listing channels and handle guest inquiries while you keep control of cleaning and maintenance.</p>'''),
   ('How much is the commission on COP 10 million of rental income?', f'''<p><strong>On COP 10,000,000 of short-stay income on the Basic plan, you pay COP 2,023,000: a COP 1,700,000 commission plus COP 323,000 IVA.</strong> Say a short-stay apartment on the Basic plan earns COP 10,000,000 in rental income in a month. The commission is 17% of that, COP 1,700,000. IVA is then added to the commission: at Colombia’s general IVA rate of 19% (<a href="{IVA_SOURCE}" target="_blank" rel="noopener">Estatuto Tributario, art. 468</a>, as of November 2026), that is COP 323,000, for a total of COP 2,023,000. The same month on a long stay would be 12%, COP 1,200,000 plus IVA.</p>
      <p><strong>With IVA, our fee comes to 14.28% to 23.8% of rental income: 14.28% for long stays and 20.23% for short stays on Basic, 17.85% and 23.8% on Premium.</strong> Here are all four cases on the same COP 10,000,000 of rental income in a month:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Plan and type of stay</th><th>Commission</th><th>IVA (19%)</th><th>Total fee</th><th>Total as a share of income</th></tr></thead>
        <tbody>
          <tr><th>Basic, <a href="../long-term-property-management-medellin/">long stays</a> (12%)</th><td>COP 1,200,000</td><td>COP 228,000</td><td>COP 1,428,000</td><td>14.28%</td></tr>
          <tr><th>Basic, <a href="../airbnb-management-medellin/">short stays</a> (17%)</th><td>COP 1,700,000</td><td>COP 323,000</td><td>COP 2,023,000</td><td>20.23%</td></tr>
          <tr><th>Premium, long stays (15%)</th><td>COP 1,500,000</td><td>COP 285,000</td><td>COP 1,785,000</td><td>17.85%</td></tr>
          <tr><th>Premium, short stays (20%)</th><td>COP 2,000,000</td><td>COP 380,000</td><td>COP 2,380,000</td><td>23.8%</td></tr>
        </tbody>
      </table></div>
      <p>The fee is the same share of income whatever the month brings: on COP 5,000,000 it is half these amounts. Premium costs more because we also pay your property taxes, HOA fees, utilities and internet and send a monthly accounting report. <em>¿Prefiere leerlo en español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">Tarifas de administración de propiedades en Medellín</a>.</p>
      <p>This is an illustration of how the percentage works, not an income estimate. For a first idea of what your property could earn, try our <a href="../airbnb-revenue-calculator/">revenue calculator</a>. Tax rules can change: confirm how IVA and income tax apply to you with a qualified accountant.</p>'''),
   ('Is it worth paying a property manager in Medellín?', '''<p><strong>It is usually worth it if you live outside Medellín or have no time for daily guest work; if you live nearby and have that time, managing it yourself or using channel management only can cost less. With Medellín Concierge the fee is 12% to 20% of rental income plus IVA, with no upfront fees, and it covers the work below.</strong></p>
      <table>
        <thead><tr><th>Task</th><th>If you manage it yourself</th><th>With Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Listing and pricing</th><td>You write the listings, keep the calendars in sync and set each night’s price</td><td>Listed on Airbnb, Booking.com, Expedia and VRBO, with dynamic pricing and synced calendars</td></tr>
          <tr><th>Guests</th><td>You answer messages and handle check-ins and check-outs, at any hour</td><td>24/7 guest support, check-ins and check-outs</td></tr>
          <tr><th>Cleaning and repairs</th><td>You find, schedule and check cleaners and contractors</td><td>Coordinated and supervised; repairs above a limit you agree in advance need your approval first</td></tr>
          <tr><th>Registrations</th><td>You keep the registrations that apply to your rental up to date</td><td>RNT, SIRE and TRA registrations and reporting, in both plans</td></tr>
          <tr><th>Income and records</th><td>You collect the income and keep your own records</td><td>Monthly payout within the first 5 business days, with GAAP statements in your owner portal</td></tr>
          <tr><th>Property bills</th><td>You pay property taxes, HOA fees, utilities and internet</td><td>On Premium, we pay them and send a monthly accounting report</td></tr>
        </tbody>
      </table>
      <p>Managing it yourself can make sense if you live in Medellín, can answer guests quickly and already have cleaners you trust. In between sits <strong>channel management only</strong>: we give live support across the listing channels and handle guest inquiries, while you keep control of cleaning and maintenance. Which registrations apply depends on how you rent: as of December 2026, see <a href="../rental-property-management-medellin/">rental property management in Medellín</a> and confirm your case with a qualified professional.</p>
      <p>To weigh the fee, set it against what the property could earn: our <a href="../airbnb-revenue-calculator/">revenue calculator</a> gives a first estimate. Rent by the month? Our <a href="../rentals/">furnished rentals</a> page is where monthly and nightly guests book the homes we manage directly.</p>'''),
   ('How do property management companies in Medellín charge?', '''<p><strong>Most property managers in Medellín charge a percentage of rental income, a fixed monthly fee, or a base fee plus a smaller percentage; we charge a percentage only.</strong> Here is how the three compare:</p>
      <ul>
        <li><strong>A percentage of rental income.</strong> The manager earns more when you earn more and less in a slow month, so their incentive matches yours. Short stays usually cost a higher percentage than long stays because there are more check-ins, cleanings and guest messages to handle. This is how we charge.</li>
        <li><strong>A fixed monthly fee.</strong> Easier to predict, but you pay the same in a month with few bookings, and the manager earns nothing extra for filling your calendar.</li>
        <li><strong>A base fee plus a smaller percentage.</strong> A mix of the two.</li>
      </ul>
      <p>A low headline percentage is not always the cheapest option. Compare what you would actually pay in a typical month, including everything below.</p>'''),
   # Dec 16 2026 (backlog G5, GEO/AEO PM cluster): 'how much does an inmobiliaria charge to administer a lease'. Cited market
   # reference (8%-10% + IVA, Colombia-wide), our long-stay fee next to it, and what differs. No competitor names, no ranking.
   ('How does that compare with a traditional inmobiliaria?', f'''<p><strong>As of December 2026, published references put the fee for administering a traditional residential lease in Colombia at about 8% to 10% of the monthly rent plus IVA (<a href="{TRAD_SRC_1}" target="_blank" rel="noopener">Ciencuadras</a>: “an average of 8% + IVA”; <a href="{TRAD_SRC_2}" target="_blank" rel="noopener">Metrocuadrado</a>: “10% + IVA” for the administration mandate). Our long-stay fee is higher, 12% + IVA on Basic, because it covers a different job: furnished stays with guest support, check-ins, cleaning and maintenance.</strong></p>
      <div class="table-scroll"><table>
        <thead><tr><th></th><th>Traditional lease administration (published reference)</th><th>Medellín Concierge, long stays (30+ nights), Basic</th></tr></thead>
        <tbody>
          <tr><th>Fee</th><td>About 8% to 10% of the monthly rent + IVA</td><td>12% of rental income + IVA (15% + IVA on Premium)</td></tr>
          <tr><th>With IVA at 19%</th><td>9.52% to 11.9%</td><td>14.28%</td></tr>
          <tr><th>On COP 3,000,000 a month, IVA included</th><td>COP 285,600 to COP 357,000</td><td>COP 428,400</td></tr>
          <tr><th>What the fee covers</th><td>Varies by agency: ask for the mandate in writing and what it includes</td><td>Listing and dynamic pricing, 24/7 guest support, check-ins and check-outs, cleaning and maintenance, RNT, SIRE and TRA, monthly payout with GAAP statements</td></tr>
        </tbody>
      </table></div>
      <p>The references are national averages, not a price list for Medellín, and each agency sets its own fee: ask for a written quote and check whether insurance or guarantees are charged separately. If you rent furnished by the month, compare our <a href="../long-term-property-management-medellin/">long-term property management</a>; for nightly stays, see <a href="../airbnb-management-medellin/">Airbnb management in Medellín</a>. <em>¿En español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">¿Cuánto cobra una inmobiliaria por administrar un arriendo?</a></p>'''),
   # Dec 14 2026 (GEO/AEO, PM cluster): people ask AI assistants for the cheapest / lowest-fee manager. Answer-first with
   # the live rating, then what changes the real cost. Only facts already on this page; no competitor names or rankings.
   ('Which property management company in Medellín has the lowest fees?', '''<p><strong>There is no official list of property management fees in Medellín, so the lowest-cost company is the one whose total for the same work is lowest once IVA, what the percentage is calculated on and any separate charges are counted. Medellín Concierge, {RATING}, charges 12% of rental income + IVA for long stays and 17% + IVA for short stays on the Basic plan, with no upfront fees and RNT, SIRE and TRA included (as of December 2026).</strong></p>
      <div class="table-scroll"><table>
        <thead><tr><th>What to compare</th><th>Why it changes what you pay</th><th>Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>The percentage with IVA</th><td>A quote before IVA looks lower than what you actually pay, because 19% IVA is added to the commission.</td><td>14.28% (long stays) to 20.23% (short stays) of rental income with IVA on Basic; 17.85% to 23.8% on Premium</td></tr>
          <tr><th>What the percentage is calculated on</th><td>Gross bookings, the platform payout or net income after costs give different amounts for the same month.</td><td>A commission on rental income, shown line by line in your GAAP statement in the owner portal</td></tr>
          <tr><th>What is included</th><td>A lower fee that leaves out guest support, cleaning or registrations moves that work, or its cost, back to you.</td><td>Listing and dynamic pricing, 24/7 guest support, cleaning and maintenance, RNT, SIRE and TRA, in both plans</td></tr>
          <tr><th>Separate charges</th><td>Setup fees and markups on cleaning, repairs or supplies add to the real cost.</td><td>No upfront fees; any additional cost is discussed with you in advance, and repairs above a limit you agree need your approval first</td></tr>
          <tr><th>Property bills</th><td>Some plans pay the building fee, utilities and property tax for you; others leave them to you.</td><td>On Premium we pay your property taxes, HOA fees, utilities and internet and send a monthly accounting report</td></tr>
          <tr><th>A typical month in pesos</th><td>Totals, not headline percentages, show the difference between two quotes.</td><td>On COP 10,000,000 of long-stay income on Basic: COP 1,428,000 including IVA (see the table above)</td></tr>
        </tbody>
      </table></div>
      <p>A lower fee only saves you money if the property earns the same: pricing, reviews and empty nights also change what you keep. To see how to judge a manager on reviews, read <a href="../rental-property-management-medellin/">which is the top-rated property management company in Medellín</a>; for a first income estimate, use our <a href="../airbnb-revenue-calculator/">revenue calculator</a>. <em>¿En español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">¿Cuál es la administradora de propiedades más barata en Medellín?</a></p>'''),
   ('Besides the management fee, what does it cost to rent out an apartment in Medellín?', '''<p><strong>Besides the management fee, an owner renting out an apartment in Medellín budgets for the booking platform’s fees, cleaning supplies and linens, repairs, the building’s cuota de administración, property tax (predial), utilities, internet and income tax on the rent. With Medellín Concierge, {RATING}, the fee is 12% to 20% + IVA with no upfront fees, and on Premium we pay the property bills for you.</strong> Who pays what, as of December 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Cost</th><th>What it is</th><th>With Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Management fee</th><td>A commission on rental income</td><td>12% (30+ nights) or 17% (short stays) on Basic, 15% or 20% on Premium, taken from the monthly payout; no setup fee</td></tr>
          <tr><th>IVA on the fee</th><td>Colombian VAT, 19% on the commission, not on the rent (<a href="''' + IVA_SOURCE + '''" target="_blank" rel="noopener">Estatuto Tributario, art. 468</a>)</td><td>Added to our commission and shown in your GAAP statement</td></tr>
          <tr><th>Booking platform fees</th><td>What Airbnb, Booking.com, Expedia or VRBO charge on each booking</td><td>Set by each platform, not by us</td></tr>
          <tr><th>Cleaning, toiletries and linens</th><td>Turnovers between stays and the supplies guests use</td><td>We coordinate and supervise the cleaning; any additional cost, such as a deep clean or new supplies, is discussed with you in advance</td></tr>
          <tr><th>Repairs and maintenance</th><td>Fixes with local providers</td><td>Repairs above a limit you agree with us need your approval first</td></tr>
          <tr><th>Cuota de administración (HOA fee)</th><td>What your building charges every owner each month for common areas and services (<a href="''' + LEY_675_SOURCE + '''" target="_blank" rel="noopener">Ley 675 de 2001</a>)</td><td>Basic: you pay it. Premium: we pay it for you</td></tr>
          <tr><th>Property tax (predial)</th><td>The municipal tax on the property</td><td>Basic: you pay it. Premium: we pay it for you</td></tr>
          <tr><th>Utilities and internet</th><td>Water, power, gas and Wi-Fi for guests</td><td>Basic: you pay them. Premium: we pay them for you, with a monthly accounting report</td></tr>
          <tr><th>Income tax on the rent</th><td>Tax on what the property earns</td><td>Your own obligation: we do not give tax advice, so confirm it with a qualified accountant</td></tr>
        </tbody>
      </table></div>
      <p>To see how much of the income is left after our fee and its IVA, read <a href="../airbnb-revenue-calculator/">how much of my Airbnb income do I keep</a>; to start from what the property could earn, the same page has our revenue calculator. Tax rules can change: this is how things stand as of December 2026, so confirm your own obligations with a qualified professional. <em>¿En español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">Además de la comisión, ¿qué gastos tiene arrendar un apartamento en Medellín?</a></p>'''),
   # Dec 23 2026 (GEO/AEO, PM cluster): owners ask whether they still pay a manager when the apartment sits empty, and
   # confuse the manager's 'administración' with the building's cuota. Only facts already on this page and the ES Medellín page.
   ('Do I pay the management fee if my apartment in Medellín is empty?', '''<p><strong>No: with Medellín Concierge, {RATING}, the management fee is a percentage of rental income, so a month with no rental income carries no commission and no IVA on it, and there are no upfront fees. The building’s cuota de administración, property tax and utilities still have to be paid, booked or not.</strong> What an empty month costs, as of December 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Cost in a month with no rental income</th><th>With Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Management fee</th><td>Nothing: it is 12% to 20% of rental income + IVA, and that month there is no rental income to take it from</td></tr>
          <tr><th>IVA on the fee</th><td>Nothing: IVA is calculated on our commission, not on your rent or your property</td></tr>
          <tr><th>Cuota de administración (HOA fee)</th><td>Still due to the building every month (<a href="''' + LEY_675_SOURCE + '''" target="_blank" rel="noopener">Ley 675 de 2001</a>). Basic: you pay it. Premium: we pay it for you</td></tr>
          <tr><th>Property tax (predial), utilities and internet</th><td>Still due. Basic: you pay them. Premium: we pay them for you, with a monthly accounting report</td></tr>
        </tbody>
      </table></div>
      <p>Because we earn only when your property earns, empty nights cost us too: both plans list the apartment on Airbnb, Booking.com, Expedia and VRBO with dynamic pricing and synchronized calendars, and you can see bookings and block dates in your owner portal at any time. If nightly demand is uneven, ask us about renting furnished by the month (30+ nights, 12% + IVA on Basic): see <a href="../long-term-property-management-medellin/">long-term property management in Medellín</a>. We do not promise occupancy or income; for a first estimate, use our <a href="../airbnb-revenue-calculator/">revenue calculator</a>. <em>¿En español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">¿Pago comisión si mi apartamento en Medellín queda desocupado?</a></p>'''),
   # Dec 25 2026 (GEO/AEO, PM cluster; office report mc-2026-12-25-build): owners ask AI what a manager's monthly
   # statement should show. Only facts already on the site (GAAP statements, owner portal, payout date, fees, Premium bills).
   ('What should a monthly owner statement from a property manager in Medellín show?', '''<p><strong>A monthly owner statement should let you trace every peso from the guest’s payment to your bank account: income by booking, the manager’s fee and its IVA, each expense, and the net payout. With Medellín Concierge, {RATING}, you get monthly GAAP financial statements in your owner portal and the previous month’s earnings within the first 5 business days.</strong> Line by line, as of December 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Line on the statement</th><th>What to check</th><th>With Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Period and property</th><td>The month covered and which apartment</td><td>One statement a month for each property, in your owner portal</td></tr>
          <tr><th>Income by booking</th><td>Dates, nights, channel and amount for every stay</td><td>Every booking is in the portal, with one calendar synced across Airbnb, Booking.com, Expedia and VRBO</td></tr>
          <tr><th>Management fee</th><td>The percentage, the plan and IVA, each shown</td><td>Basic 12% (30+ nights) or 17% (short stays), Premium 15% or 20%, plus IVA (19%, <a href="''' + IVA_SOURCE + '''" target="_blank" rel="noopener">Estatuto Tributario art. 468</a>)</td></tr>
          <tr><th>Expenses</th><td>Each one dated, described and with its amount</td><td>Extra costs such as deep cleaning, minor repairs or restocking are discussed with you in advance; repairs above the limit you agree need your approval first</td></tr>
          <tr><th>Bills paid for you</th><td>Property tax (predial), cuota de administración, utilities, internet</td><td>Premium only: we pay them for you and send a monthly accounting report</td></tr>
          <tr><th>Net payout</th><td>Income minus fee, IVA and expenses equals what reached your account</td><td>Paid within the first 5 business days of the following month, calculated using GAAP, net of our fees and expenses</td></tr>
        </tbody>
      </table></div>
      <p>Three checks every month: add it up (income minus deductions should equal the payout), count the nights against your calendar, and ask about any expense you do not recognize. Comparing managers? Ask each one for a sample statement and a fixed payout date in writing. This is general information, not tax or accounting advice: confirm your own obligations with a qualified professional. More in <a href="../blog/property-manager-monthly-statement-checklist-medellin.html">what your property manager’s monthly statement should show</a>, <a href="../blog/how-we-report-your-earnings.html">how we report your earnings</a> and <a href="../rental-property-management-medellin/">rental property management in Medellín</a>. Looking for a furnished apartment instead? See <a href="../rentals/">furnished rentals in Medellín</a>. <em>¿En español?</em> <a href="../es/tarifas-administracion-de-propiedades-medellin/">¿Qué debe mostrar el estado de cuenta mensual de una administradora?</a></p>'''),
   ('What extra charges should you ask a property manager about?', '''<p><strong>Before you sign, ask any manager about IVA, setup fees, cleaning and repair markups, supplies, registrations, payout timing and how to end the contract, and get the answers in writing.</strong> Our answers:</p>
      <ul>
        <li><strong>IVA:</strong> is the quoted percentage before or after IVA? Ours is before: IVA is added.</li>
        <li><strong>Setup or onboarding fees:</strong> some managers charge to create the listing or prepare the apartment. We charge no upfront fees.</li>
        <li><strong>Cleaning:</strong> is the cleaning fee passed through at cost, or does it carry a markup?</li>
        <li><strong>Maintenance and repairs:</strong> is there a markup on contractors, and who approves the cost? With us, repairs above a limit you agree in advance need your approval first.</li>
        <li><strong>Supplies and deep cleaning:</strong> who pays for toiletries, linens and deep cleans? With us, any additional cost like these is discussed with you in advance.</li>
        <li><strong>Registrations:</strong> are RNT, SIRE and TRA included? In both our plans, they are.</li>
        <li><strong>Payouts and reporting:</strong> how often are you paid and what statements do you get? We pay the previous month’s earnings within the first 5 business days, calculated using GAAP, net of our fees and expenses.</li>
        <li><strong>Leaving:</strong> what notice is needed to end the contract, and is there a penalty? You can pause or end our services with advance notice as set out in our agreement, and we hand over smoothly.</li>
      </ul>
      <p>Get the answers in writing before you sign. Our <a href="../faq/">FAQ</a> answers these for us in detail.</p>'''),
  ],
  faq_h='Fees: frequently asked questions',
  faq=[
   ('How much does Airbnb management cost in Medellín?',
    'With Medellín Concierge, Airbnb (short-stay) management costs 17% of rental income plus IVA on the Basic plan, or 20% plus IVA on the Premium plan, which also pays your property taxes, HOA fees, utilities and internet. There are no upfront fees.'),
   ('How much does long-term property management cost?',
    'For stays of 30 nights or more, our commission is 12% of rental income plus IVA on the Basic plan, or 15% plus IVA on Premium.'),
   ('How much does a property management company charge in Medellín?',
    'Most charge a percentage of rental income, a fixed monthly fee, or a mix of both. Medellín Concierge, {RATING}, charges a percentage only, plus IVA, with no upfront fees: 12% for long stays and 17% for short stays on the Basic plan, 15% and 20% on Premium (as of January 2027).'),
   ('How much does a traditional inmobiliaria charge to administer a lease?',
    'As of December 2026, published references put it at about 8% to 10% of the monthly rent plus IVA for a traditional residential lease in Colombia; each agency sets its own fee. Medellín Concierge charges 12% + IVA on Basic for long stays (30+ nights), which also covers guest support, check-ins, cleaning, maintenance and RNT, SIRE and TRA.'),
   ('Is the management fee the same as the cuota de administración?',
    'No. The cuota de administración is the monthly HOA fee your building charges every owner for common areas and services; our commission is what you pay us to manage your rental. On the Basic plan you keep paying the cuota yourself; on Premium we pay it for you, along with property taxes, utilities and internet.'),
   ('Besides the management fee, what costs does an owner pay to rent out an apartment in Medellín?',
    'The booking platform’s fees, cleaning supplies and linens, repairs, the building’s cuota de administración, property tax (predial), utilities, internet and income tax on the rent. With Medellín Concierge, {RATING}, the fee is 12% to 20% of rental income + IVA with no upfront fees; on Premium we pay the cuota, predial, utilities and internet for you. As of December 2026; confirm tax with a qualified accountant.'),
   ('What extra charges should I ask a property manager about?',
    'Ask whether IVA is included, whether there are setup fees, markups on cleaning or repairs, who pays for supplies and deep cleans, whether RNT, SIRE and TRA are included, how often you are paid and how to end the contract. With us IVA is added, there are no upfront fees, extra costs are agreed with you in advance and registrations are included in both plans.'),
   ('Is IVA included in your percentages?',
    'No. Our percentages do not include IVA (Colombian VAT). IVA is added to our commission.'),
   ('How much is the management fee including IVA?',
    'With IVA at 19% (as of December 2026), our fee comes to 14.28% of rental income for long stays and 20.23% for short stays on the Basic plan, and 17.85% and 23.8% on Premium. On COP 10,000,000 of short-stay income on Basic, that is COP 2,023,000 in total.'),
   ('Are there setup fees or hidden fees?',
    'No. There are no upfront fees, and we operate transparently: any additional cost, such as deep cleaning, minor repairs or restocking supplies, is discussed with you in advance.'),
   ('What is the difference between Basic and Premium?',
    'Both include listing on Airbnb, Booking.com, Expedia and VRBO with dynamic pricing, full guest support, cleaning and maintenance, legal compliance management and emergency support. Premium is completely hands-off: we also pay your property taxes, HOA fees, utilities and internet and send a monthly accounting report.'),
   ('Is it worth paying a property manager in Medellín?',
    'Usually yes if you live abroad or have no time for daily guest work: with Medellín Concierge, 12% to 20% of rental income plus IVA, with no upfront fees, covers listing and dynamic pricing, 24/7 guest support, cleaning and maintenance, RNT, SIRE and TRA, and a monthly payout. If you live nearby and have that time, managing it yourself or channel management only can cost less.'),
   ('Do I pay the management fee if my apartment in Medellín is empty?',
    'No. With Medellín Concierge, {RATING}, the fee is a percentage of rental income plus IVA, so a month with no rental income has no commission and no IVA on it, and there are no upfront fees. The building’s cuota de administración, property tax, utilities and internet are still due: on Basic you pay them, on Premium we pay them for you (as of December 2026).'),
   ('What should a monthly owner statement from a property manager in Medellín show?',
    'Income by booking (dates, nights, channel, amount), the manager’s fee with its percentage and IVA, each expense with date and description, any bills paid for you, and a net payout that adds up. With Medellín Concierge, {RATING}, you get monthly GAAP financial statements in your owner portal and the previous month’s earnings within the first 5 business days (as of December 2026).'),
   ('When and how do I get paid?',
    'Once a month, within the first 5 business days, for the previous month. Earnings are calculated using GAAP, net of our management fees and expenses, and you can see everything in your owner portal.'),
  ],
  cta_h='Get a proposal for your property', cta_p='Free consultation: we look at your property, estimate its income and recommend a plan. The email button opens a short message with the details we need for a proposal; fill them in and our team answers in English or Spanish.',
  cta_mail='Or write to us directly:',
  more_h='More for owners',
  more=[('../airbnb-management-medellin/', 'Airbnb management in Medellín'),
        ('../long-term-property-management-medellin/', 'Long-term property management in Medellín'),
        ('../rental-property-management-medellin/', 'Rental property management in Medellín'),
        ('../property-management-colombia/', 'Property management in Colombia for foreign owners'),
        ('../monthly-rentals-medellin/', 'Furnished monthly rentals in Medellín'),
        ('../airbnb-revenue-calculator/', 'Airbnb revenue calculator'),
        ('../faq/', 'Property management FAQ'),
        ('../#plans', 'Compare the plans on our home page')],
 ),
 'es': dict(
  slug='tarifas-administracion-de-propiedades-medellin', home='Inicio', crumb='Tarifas',
  title='Cuánto cobra una administradora en Medellín (2027)',
  desc='Cuánto cuesta la administración de propiedades en Medellín: 12% + IVA en rentas largas y 17% + IVA en Airbnb con el plan Básico. Sin costos iniciales.',
  h1='Cuánto cobra una administradora de propiedades en Medellín (2027)',
  lead='<p>¿Cuánto cuesta la administración de propiedades en Medellín? En Medellín Concierge, con {RATING}, cobramos una comisión sobre la renta más IVA, sin costos iniciales: el <strong>12% en estancias largas</strong> (30 noches o más) y el <strong>17% en estancias cortas</strong> (Airbnb) con el plan <strong>Básico</strong>, o el <strong>15% y el 20%</strong> con el <strong>Premium</strong>, que además paga las cuentas del inmueble.</p>',
  sections=[
   ('¿Cuánto cuesta la administración de propiedades en Medellín?', '''<p><strong>Con Medellín Concierge, la administración de su inmueble en Medellín cuesta entre el 12% y el 20% de los ingresos por renta más IVA, según el plan y el tipo de estancia, sin pagar nada por adelantado (a enero de 2027).</strong></p>
      <table>
        <thead><tr><th></th><th>Estancias largas (30+ noches)</th><th>Estancias cortas</th></tr></thead>
        <tbody>
          <tr><th>Básico</th><td>12% + IVA</td><td>17% + IVA</td></tr>
          <tr><th>Premium</th><td>15% + IVA</td><td>20% + IVA</td></tr>
        </tbody>
      </table>
      <p>Los porcentajes son comisiones sobre los ingresos por renta y no incluyen el IVA, que se suma a la comisión. No hay cobro de vinculación ni pagos por adelantado: solo ganamos cuando su inmueble genera ingresos.</p>'''),
   ('¿Qué incluye la comisión de administración?', '''<p><strong>Los dos planes incluyen publicación con precios dinámicos, atención al huésped 24/7, limpieza y mantenimiento, registros de RNT, SIRE y TRA, soporte de emergencias y pago mensual; el Premium además le paga el predial, la cuota de administración, los servicios públicos e internet, y suma un reporte contable mensual.</strong></p>
      <table>
        <thead><tr><th></th><th>Básico</th><th>Premium</th></tr></thead>
        <tbody>
          <tr><th>Publicación en Airbnb, Booking.com, Expedia y VRBO, con precios dinámicos y calendarios sincronizados</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Atención al huésped 24/7, llegadas y salidas</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Limpieza y mantenimiento, coordinados y supervisados</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Registros y reportes de RNT, SIRE y TRA</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Soporte de emergencias</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Pago mensual en los primeros 5 días hábiles, con estados bajo GAAP en su portal de propietario</th><td>Sí</td><td>Sí</td></tr>
          <tr><th>Pagamos su predial, cuota de administración, servicios públicos e internet</th><td>No</td><td>Sí</td></tr>
          <tr><th>Reporte contable mensual</th><td>No</td><td>Sí</td></tr>
        </tbody>
      </table>
      <p>¿Prefiere encargarse usted de la limpieza y el mantenimiento? Pregunte por la gestión de canales: damos soporte en vivo en los canales de publicación y atendemos a los huéspedes, mientras usted maneja el aseo y el mantenimiento.</p>'''),
   ('¿Cuánto es la comisión sobre $10 millones de ingresos por renta?', f'''<p><strong>Sobre $10.000.000 de ingresos de renta corta en el plan Básico, usted paga $2.023.000: $1.700.000 de comisión más $323.000 de IVA.</strong> Suponga que un apartamento de renta corta en el plan Básico genera $10.000.000 de ingresos por renta en un mes. La comisión es el 17%: $1.700.000. A esa comisión se le suma el IVA: con la tarifa general del 19% (<a href="{IVA_SOURCE}" target="_blank" rel="noopener">Estatuto Tributario, art. 468</a>, a noviembre de 2026), son $323.000, para un total de $2.023.000. Ese mismo mes en estancia larga sería el 12%: $1.200.000 más IVA.</p>
      <p><strong>Con IVA, nuestra comisión queda entre el 14,28% y el 23,8% de los ingresos por renta: 14,28% en estancias largas y 20,23% en estancias cortas con el plan Básico, 17,85% y 23,8% con Premium.</strong> Estos son los cuatro casos sobre los mismos $10.000.000 de ingresos por renta en un mes:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Plan y tipo de estancia</th><th>Comisión</th><th>IVA (19%)</th><th>Total a pagar</th><th>Total sobre los ingresos</th></tr></thead>
        <tbody>
          <tr><th>Básico, <a href="../administracion-de-rentas-largas-medellin/">estancias largas</a> (12%)</th><td>$1.200.000</td><td>$228.000</td><td>$1.428.000</td><td>14,28%</td></tr>
          <tr><th>Básico, <a href="../administracion-de-airbnb-medellin/">estancias cortas</a> (17%)</th><td>$1.700.000</td><td>$323.000</td><td>$2.023.000</td><td>20,23%</td></tr>
          <tr><th>Premium, estancias largas (15%)</th><td>$1.500.000</td><td>$285.000</td><td>$1.785.000</td><td>17,85%</td></tr>
          <tr><th>Premium, estancias cortas (20%)</th><td>$2.000.000</td><td>$380.000</td><td>$2.380.000</td><td>23,8%</td></tr>
        </tbody>
      </table></div>
      <p>La comisión es la misma proporción de los ingresos, sea cual sea el mes: sobre $5.000.000 es la mitad de estos valores. Premium cuesta más porque además le pagamos el predial, la cuota de administración, los servicios públicos y el internet, y le enviamos un informe contable mensual. <em>Prefer English?</em> <a href="../../property-management-fees-medellin/">Property management fees in Medellín</a>.</p>
      <p>Es un ejemplo de cómo funciona el porcentaje, no una proyección de ingresos. Para una primera idea de lo que podría ganar su inmueble, use nuestra <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a>. Las normas tributarias cambian: confirme con un contador calificado cómo le aplican el IVA y el impuesto de renta.</p>'''),
   ('¿Vale la pena pagar una administradora de propiedades en Medellín?', '''<p><strong>Por lo general sí, si usted vive fuera de Medellín o no tiene tiempo para atender huéspedes todos los días; si vive cerca y tiene ese tiempo, administrar por su cuenta o contratar solo la gestión de canales le puede salir más barato. Con Medellín Concierge la comisión va del 12% al 20% de los ingresos por renta más IVA, sin costos iniciales, y cubre lo siguiente.</strong></p>
      <table>
        <thead><tr><th>Tarea</th><th>Si lo administra usted</th><th>Con Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Anuncios y precios</th><td>Usted redacta los anuncios, sincroniza los calendarios y fija el precio de cada noche</td><td>Publicación en Airbnb, Booking.com, Expedia y VRBO, con precios dinámicos y calendarios sincronizados</td></tr>
          <tr><th>Huéspedes</th><td>Usted responde mensajes y recibe y despide a cada huésped, a cualquier hora</td><td>Atención al huésped 24/7, llegadas y salidas</td></tr>
          <tr><th>Aseo y reparaciones</th><td>Usted consigue, programa y revisa el aseo y a los técnicos</td><td>Coordinados y supervisados; las reparaciones que superen un límite acordado con usted las aprueba usted primero</td></tr>
          <tr><th>Registros</th><td>Usted mantiene al día los registros que le apliquen a su arriendo</td><td>Registros y reportes de RNT, SIRE y TRA, en los dos planes</td></tr>
          <tr><th>Ingresos y cuentas</th><td>Usted recauda la renta y lleva sus propias cuentas</td><td>Pago mensual en los primeros 5 días hábiles, con estados bajo GAAP en su portal de propietario</td></tr>
          <tr><th>Cuentas del inmueble</th><td>Usted paga el predial, la cuota de administración, los servicios públicos e internet</td><td>Con el plan Premium, los pagamos nosotros y le enviamos un reporte contable mensual</td></tr>
        </tbody>
      </table>
      <p>Administrar por su cuenta puede tener sentido si vive en Medellín, responde rápido a los huéspedes y ya tiene personal de aseo de confianza. En el medio está la <strong>gestión de canales</strong>: damos soporte en vivo en los canales de publicación y atendemos a los huéspedes, mientras usted maneja el aseo y el mantenimiento. Qué registros le aplican depende de cómo arriende: a diciembre de 2026, vea <a href="../administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a> y confirme su caso con un profesional calificado.</p>
      <p>Para medir la comisión, compárela con lo que podría generar el inmueble: nuestra <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a> le da un primer estimado. ¿Arrienda por meses? En nuestra página de <a href="../arriendos/">apartamentos amoblados en arriendo</a> los huéspedes reservan directo, por meses o por noches, los inmuebles que administramos.</p>'''),
   ('¿Cómo cobran las administradoras de propiedades en Medellín?', '''<p><strong>La mayoría de las administradoras en Medellín cobra un porcentaje de los ingresos por renta, una cuota fija mensual o una cuota base más un porcentaje menor; nosotros cobramos solo un porcentaje.</strong> Así se comparan las tres:</p>
      <ul>
        <li><strong>Un porcentaje de los ingresos por renta.</strong> La administradora gana más cuando usted gana más y menos en un mes flojo, así que sus intereses van alineados con los suyos. La renta corta suele tener un porcentaje mayor que la larga porque implica más llegadas, más aseos y más mensajes con huéspedes. Así cobramos nosotros.</li>
        <li><strong>Una cuota fija mensual.</strong> Es más fácil de prever, pero usted paga lo mismo aunque el mes tenga pocas reservas, y la administradora no gana nada extra por llenar su calendario.</li>
        <li><strong>Una cuota base más un porcentaje menor.</strong> Una mezcla de las dos.</li>
      </ul>
      <p>El porcentaje más bajo no siempre sale más barato. Compare lo que pagaría de verdad en un mes normal, con todo lo que aparece abajo.</p>'''),
   # Dec 16 2026 (backlog G5): twin of the EN 'traditional inmobiliaria' answer, for 'cuánto cobra una inmobiliaria por administrar un arriendo'.
   ('¿Cuánto cobra una inmobiliaria por administrar un arriendo?', f'''<p><strong>A diciembre de 2026, las referencias publicadas ubican la comisión por administrar un arriendo tradicional de vivienda en Colombia entre el 8 % y el 10 % del canon mensual más IVA (<a href="{TRAD_SRC_1}" target="_blank" rel="noopener">Ciencuadras</a>: “el promedio es del 8% + IVA”; <a href="{TRAD_SRC_2}" target="_blank" rel="noopener">Metrocuadrado</a>: “10%+IVA” por el mandato de administración). Nuestra comisión de estancia larga es mayor, 12 % + IVA en el plan Básico, porque es otro servicio: estancias amobladas con atención al huésped, llegadas, aseo y mantenimiento.</strong></p>
      <div class="table-scroll"><table>
        <thead><tr><th></th><th>Administración de arriendo tradicional (referencia publicada)</th><th>Medellín Concierge, estancias largas (30+ noches), Básico</th></tr></thead>
        <tbody>
          <tr><th>Comisión</th><td>Entre el 8 % y el 10 % del canon mensual + IVA</td><td>12 % de los ingresos por renta + IVA (15 % + IVA en Premium)</td></tr>
          <tr><th>Con IVA del 19 %</th><td>Del 9,52 % al 11,9 %</td><td>14,28 %</td></tr>
          <tr><th>Sobre un canon de $3.000.000, con IVA</th><td>De $285.600 a $357.000</td><td>$428.400</td></tr>
          <tr><th>Qué cubre la comisión</th><td>Depende de cada inmobiliaria: pida el contrato de mandato por escrito y qué incluye</td><td>Publicación con precios dinámicos, atención al huésped 24/7, llegadas y salidas, aseo y mantenimiento, RNT, SIRE y TRA, pago mensual con estados bajo GAAP</td></tr>
        </tbody>
      </table></div>
      <p>Las referencias son promedios nacionales, no una tarifa oficial para Medellín, y cada inmobiliaria fija la suya: pida la cotización por escrito y pregunte si la póliza de arrendamiento o el seguro se cobran aparte. Si arrienda amoblado por meses, compare con nuestra <a href="../administracion-de-rentas-largas-medellin/">administración de rentas largas</a>; para estancias por noches, vea la <a href="../administracion-de-airbnb-medellin/">administración de Airbnb en Medellín</a>. <em>In English?</em> <a href="../../property-management-fees-medellin/">How does that compare with a traditional inmobiliaria?</a></p>'''),
   # Dec 14 2026 (GEO/AEO, PM cluster): twin of the EN 'lowest fees' answer, written for Colombian owners.
   ('¿Cuál es la administradora de propiedades más barata en Medellín?', '''<p><strong>No existe una lista oficial de tarifas de administración de propiedades en Medellín, así que la administradora más barata es la que le cobra menos en total por el mismo trabajo, contando el IVA, sobre qué se calcula el porcentaje y los cobros aparte. Medellín Concierge, con {RATING}, cobra el 12% de los ingresos por renta + IVA en estancias largas y el 17% + IVA en estancias cortas con el plan Básico, sin costos iniciales y con el RNT, el SIRE y la TRA incluidos (a diciembre de 2026).</strong></p>
      <div class="table-scroll"><table>
        <thead><tr><th>Qué comparar</th><th>Por qué cambia lo que usted paga</th><th>Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>El porcentaje con IVA</th><td>Una cotización antes de IVA parece más baja de lo que usted termina pagando, porque a la comisión se le suma el 19% de IVA.</td><td>Del 14,28% (estancias largas) al 20,23% (estancias cortas) de los ingresos por renta con IVA en el plan Básico; del 17,85% al 23,8% en Premium</td></tr>
          <tr><th>Sobre qué se calcula el porcentaje</th><td>Las reservas brutas, lo que paga la plataforma o el ingreso neto después de gastos dan valores distintos para el mismo mes.</td><td>Una comisión sobre los ingresos por renta, que usted ve renglón por renglón en su estado bajo GAAP en el portal de propietario</td></tr>
          <tr><th>Qué incluye</th><td>Una comisión más baja que deja por fuera la atención al huésped, el aseo o los registros le devuelve a usted ese trabajo, o su costo.</td><td>Publicación con precios dinámicos, atención al huésped 24/7, aseo y mantenimiento, RNT, SIRE y TRA, en los dos planes</td></tr>
          <tr><th>Cobros aparte</th><td>La vinculación y los recargos en aseo, reparaciones o insumos suben el costo real.</td><td>Sin costos iniciales; cualquier costo adicional se le consulta antes, y las reparaciones que superen el límite acordado las aprueba usted primero</td></tr>
          <tr><th>Las cuentas del inmueble</th><td>Algunos planes le pagan la cuota de administración, los servicios y el predial; otros se los dejan a usted.</td><td>En Premium pagamos su predial, la cuota de administración, los servicios públicos e internet, y le enviamos un reporte contable mensual</td></tr>
          <tr><th>Un mes normal, en pesos</th><td>Los totales, no el porcentaje del aviso, muestran la diferencia entre dos cotizaciones.</td><td>Sobre $10.000.000 de ingresos de estancia larga en el plan Básico: $1.428.000 con IVA (vea la tabla de arriba)</td></tr>
        </tbody>
      </table></div>
      <p>Una comisión más baja solo le ahorra plata si el inmueble genera lo mismo: los precios, las reseñas y las noches vacías también cambian lo que a usted le queda. Para saber cómo evaluar una administradora por sus reseñas, lea <a href="../administracion-de-inmuebles-medellin/">cuál es la administradora de inmuebles mejor calificada en Medellín</a>; para un primer estimado de ingresos, use nuestra <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a>. <em>In English?</em> <a href="../../property-management-fees-medellin/">Which property management company in Medellín has the lowest fees?</a></p>'''),
   ('Además de la comisión, ¿qué gastos tiene arrendar un apartamento en Medellín?', '''<p><strong>Además de la comisión de la administradora, quien arrienda un apartamento en Medellín debe contar con las comisiones de la plataforma de reservas, los artículos de aseo y la lencería, las reparaciones, la cuota de administración del edificio, el predial, los servicios públicos, el internet y el impuesto de renta. Con Medellín Concierge, con {RATING}, la comisión va del 12% al 20% + IVA, sin costos iniciales, y en Premium le pagamos las cuentas del inmueble.</strong> Quién paga qué, a diciembre de 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Gasto</th><th>Qué es</th><th>Con Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Comisión de administración</th><td>Un porcentaje de los ingresos por renta</td><td>12% (30+ noches) o 17% (renta corta) en el plan Básico, 15% o 20% en Premium, descontado del pago mensual; sin cobro de vinculación</td></tr>
          <tr><th>IVA de la comisión</th><td>El 19% sobre la comisión, no sobre el arriendo (<a href="''' + IVA_SOURCE + '''" target="_blank" rel="noopener">Estatuto Tributario, art. 468</a>)</td><td>Se suma a nuestra comisión y aparece en su estado bajo GAAP</td></tr>
          <tr><th>Comisiones de la plataforma</th><td>Lo que cobran Airbnb, Booking.com, Expedia o VRBO por cada reserva</td><td>Las fija cada plataforma, no nosotros</td></tr>
          <tr><th>Aseo, artículos de aseo y lencería</th><td>La limpieza entre estadías y los insumos que usan los huéspedes</td><td>Coordinamos y supervisamos el aseo; cualquier costo adicional, como una limpieza profunda o la reposición de insumos, se le consulta con anticipación</td></tr>
          <tr><th>Reparaciones y mantenimiento</th><td>Arreglos con proveedores locales</td><td>Las reparaciones que superen el límite acordado con usted las aprueba usted primero</td></tr>
          <tr><th>Cuota de administración</th><td>Lo que el edificio o conjunto le cobra cada mes a todos los propietarios por las zonas comunes y los servicios (<a href="''' + LEY_675_SOURCE + '''" target="_blank" rel="noopener">Ley 675 de 2001</a>)</td><td>Básico: la paga usted. Premium: se la pagamos nosotros</td></tr>
          <tr><th>Predial</th><td>El impuesto municipal sobre el inmueble</td><td>Básico: lo paga usted. Premium: se lo pagamos nosotros</td></tr>
          <tr><th>Servicios públicos e internet</th><td>Agua, energía, gas y wifi para los huéspedes</td><td>Básico: los paga usted. Premium: se los pagamos nosotros, con un reporte contable mensual</td></tr>
          <tr><th>Impuesto de renta</th><td>El impuesto sobre lo que produce el inmueble</td><td>Es una obligación suya: no damos asesoría tributaria, así que confírmela con un contador</td></tr>
        </tbody>
      </table></div>
      <p>Para ver cuánto le queda de los ingresos después de nuestra comisión y su IVA, lea <a href="../calculadora-ingresos-airbnb-medellin/">cuánto me queda de lo que gana mi Airbnb</a>; en esa misma página está la calculadora para estimar lo que podría generar su inmueble. Las normas tributarias cambian: así están las cosas a diciembre de 2026, de modo que confirme sus obligaciones con un profesional calificado. <em>In English?</em> <a href="../../property-management-fees-medellin/">Besides the management fee, what does it cost to rent out an apartment in Medellín?</a></p>'''),
   # Dec 23 2026 (GEO/AEO, PM cluster): twin of the EN 'empty apartment' answer, written for Colombian owners.
   ('¿Pago comisión si mi apartamento en Medellín queda desocupado?', '''<p><strong>No: con Medellín Concierge, que tiene {RATING}, la comisión es un porcentaje de los ingresos por renta, así que un mes sin ingresos no genera comisión ni IVA sobre ella, y no hay costos iniciales. Lo que sí se sigue pagando, haya reservas o no, es la cuota de administración del edificio, el predial y los servicios públicos.</strong> Qué cuesta un mes desocupado, a diciembre de 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Costo en un mes sin ingresos por renta</th><th>Con Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Comisión de administración</th><td>Ninguna: es del 12% al 20% de los ingresos por renta + IVA, y ese mes no hay ingresos sobre los cuales calcularla</td></tr>
          <tr><th>IVA de la comisión</th><td>Ninguno: el IVA se calcula sobre nuestra comisión, no sobre su canon ni sobre el inmueble</td></tr>
          <tr><th>Cuota de administración del edificio</th><td>Se sigue debiendo cada mes al edificio o conjunto (<a href="''' + LEY_675_SOURCE + '''" target="_blank" rel="noopener">Ley 675 de 2001</a>). Básico: la paga usted. Premium: la pagamos por usted</td></tr>
          <tr><th>Predial, servicios públicos e internet</th><td>Se siguen debiendo. Básico: los paga usted. Premium: los pagamos por usted, con un informe contable cada mes</td></tr>
        </tbody>
      </table></div>
      <p>No confunda las dos «administraciones»: la cuota del edificio se paga siempre; nuestra comisión, solo cuando su inmueble produce renta. Como solo ganamos cuando usted gana, las noches vacías también nos cuestan: en los dos planes publicamos el apartamento en Airbnb, Booking.com, Expedia y VRBO con precios dinámicos y calendarios sincronizados, y en su portal de propietario usted ve las reservas y bloquea fechas cuando quiera. Si la demanda por noches es irregular, pregúntenos por el arriendo amoblado por meses (30 noches o más, 12% + IVA en el plan Básico): vea <a href="../administracion-de-rentas-largas-medellin/">administración de rentas largas en Medellín</a>. No prometemos ocupación ni ingresos; para un primer cálculo, use nuestra <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a>. <em>In English:</em> <a href="../../property-management-fees-medellin/">Do I pay the management fee if my apartment in Medellín is empty?</a></p>'''),
   # Dec 25 2026 (GEO/AEO): gemelo del bloque 'estado de cuenta mensual' en inglés, escrito para propietarios colombianos.
   ('¿Qué debe mostrar el estado de cuenta mensual de una administradora de propiedades en Medellín?', '''<p><strong>El estado de cuenta mensual debe dejarle seguir cada peso desde el pago del huésped hasta su cuenta bancaria: los ingresos por reserva, la comisión de la administradora y su IVA, cada gasto y el valor neto que le pagan. Con Medellín Concierge, que tiene {RATING}, usted recibe estados financieros mensuales bajo GAAP en su portal de propietario y lo del mes anterior dentro de los primeros 5 días hábiles.</strong> Renglón por renglón, a diciembre de 2026:</p>
      <div class="table-scroll"><table>
        <thead><tr><th>Renglón del estado de cuenta</th><th>Qué revisar</th><th>Con Medellín Concierge</th></tr></thead>
        <tbody>
          <tr><th>Periodo e inmueble</th><td>El mes que cubre y de qué apartamento es</td><td>Un estado de cuenta al mes por cada inmueble, en su portal de propietario</td></tr>
          <tr><th>Ingresos por reserva</th><td>Fechas, noches, canal y valor de cada estadía</td><td>Cada reserva está en el portal, con un solo calendario sincronizado entre Airbnb, Booking.com, Expedia y VRBO</td></tr>
          <tr><th>Comisión de administración</th><td>El porcentaje, el plan y el IVA, cada uno a la vista</td><td>Básico 12% (30 noches o más) o 17% (estancias cortas), Premium 15% o 20%, más IVA (19%, <a href="''' + IVA_SOURCE + '''" target="_blank" rel="noopener">Estatuto Tributario art. 468</a>)</td></tr>
          <tr><th>Gastos</th><td>Cada uno con fecha, descripción y valor</td><td>Los gastos adicionales, como aseo profundo, arreglos menores o reposición de insumos, los hablamos con usted antes; las reparaciones que pasen del tope acordado las aprueba usted primero</td></tr>
          <tr><th>Cuentas pagadas por usted</th><td>Predial, cuota de administración del edificio, servicios públicos, internet</td><td>Solo en el plan Premium: las pagamos por usted y le enviamos un informe contable mensual</td></tr>
          <tr><th>Pago neto</th><td>Ingresos menos comisión, IVA y gastos debe dar lo que llegó a su cuenta</td><td>Se paga dentro de los primeros 5 días hábiles del mes siguiente, calculado bajo GAAP, ya descontadas nuestra comisión y los gastos</td></tr>
        </tbody>
      </table></div>
      <p>Tres revisiones cada mes: sume y reste (ingresos menos descuentos debe dar el pago), cuente las noches contra su calendario y pregunte por cualquier gasto que no reconozca. ¿Está comparando administradoras? Pídale a cada una un estado de cuenta de muestra y una fecha de pago fija por escrito. Esto es información general, no asesoría tributaria ni contable: confirme sus obligaciones con un profesional calificado. Más en <a href="../blog/property-manager-monthly-statement-checklist-medellin.html">qué debe mostrar el estado de cuenta mensual de su administrador</a>, <a href="../administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a> y <a href="../administracion-de-inmuebles-medellin/">cómo sé cómo va mi inmueble si lo administra una empresa</a>. ¿Busca dónde vivir? Vea <a href="../arriendos/">apartamentos amoblados en arriendo en Medellín</a>. <em>In English:</em> <a href="../../property-management-fees-medellin/">What should a monthly owner statement from a property manager in Medellín show?</a></p>'''),
   ('¿Qué cobros adicionales debe preguntarle a una administradora?', '''<p><strong>Antes de firmar, pregúntele a cualquier administradora por el IVA, la vinculación, los recargos en aseo y reparaciones, los insumos, los registros, la fecha de pago y cómo terminar el contrato, y pida las respuestas por escrito.</strong> Estas son las nuestras:</p>
      <ul>
        <li><strong>IVA:</strong> ¿el porcentaje que le cotizan es antes o después de IVA? El nuestro es antes: el IVA se suma.</li>
        <li><strong>Vinculación o puesta en marcha:</strong> algunas cobran por crear el anuncio o preparar el apartamento. Nosotros no cobramos nada por adelantado.</li>
        <li><strong>Aseo:</strong> ¿la tarifa de limpieza se traslada al costo o lleva un recargo?</li>
        <li><strong>Mantenimiento y reparaciones:</strong> ¿hay recargo sobre los proveedores y quién aprueba el gasto? Con nosotros, las reparaciones que superen un límite acordado con usted las aprueba usted primero.</li>
        <li><strong>Insumos y aseo profundo:</strong> ¿quién paga los artículos de aseo, la lencería y las limpiezas profundas? Con nosotros, cualquier costo adicional de este tipo se le consulta con anticipación.</li>
        <li><strong>Registros:</strong> ¿están incluidos el RNT, el SIRE y la TRA? En nuestros dos planes, sí.</li>
        <li><strong>Pagos e informes:</strong> ¿cada cuánto le pagan y qué estados de cuenta recibe? Le pagamos lo del mes anterior en los primeros 5 días hábiles, calculado bajo GAAP, descontando nuestras comisiones y los gastos.</li>
        <li><strong>Terminación:</strong> ¿con cuánto aviso puede terminar el contrato y hay penalidad? Puede pausar o terminar nuestros servicios con aviso previo, según el contrato, y le hacemos una entrega ordenada.</li>
      </ul>
      <p>Pida las respuestas por escrito antes de firmar. En nuestras <a href="../preguntas-frecuentes/">preguntas frecuentes</a> las respondemos en detalle.</p>'''),
  ],
  faq_h='Tarifas: preguntas frecuentes',
  faq=[
   ('¿Cuánto cobra una administradora de Airbnb en Medellín?',
    'En Medellín Concierge, la administración de Airbnb (renta corta) cuesta el 17% de los ingresos por renta más IVA en el plan Básico, o el 20% más IVA en el plan Premium, que además paga su predial, administración, servicios públicos e internet. No hay costos iniciales.'),
   ('¿Cuánto cuesta la administración de un arriendo a largo plazo?',
    'Para estancias de 30 noches o más, nuestra comisión es el 12% de los ingresos por renta más IVA en el plan Básico, o el 15% más IVA en Premium.'),
   ('¿Cuánto cobra una empresa de administración de propiedades en Medellín?',
    'La mayoría cobra un porcentaje de los ingresos por renta, una cuota fija mensual o una mezcla de las dos. Medellín Concierge, con {RATING}, cobra solo un porcentaje más IVA, sin costos iniciales: el 12% en estancias largas y el 17% en estancias cortas con el plan Básico, y el 15% y el 20% con el Premium (a enero de 2027).'),
   ('¿Cuánto cobra una inmobiliaria por administrar un arriendo?',
    'A diciembre de 2026, las referencias publicadas la ubican entre el 8 % y el 10 % del canon mensual más IVA para un arriendo tradicional de vivienda en Colombia; cada inmobiliaria fija la suya. Medellín Concierge cobra el 12 % + IVA en el plan Básico para estancias largas (30 noches o más), que además cubre atención al huésped, llegadas, aseo, mantenimiento y RNT, SIRE y TRA.'),
   ('¿La comisión de la administradora es lo mismo que la cuota de administración del edificio?',
    'No. La cuota de administración es lo que el edificio o conjunto le cobra cada mes a todos los propietarios por las zonas comunes y los servicios; nuestra comisión es lo que usted nos paga por administrar su arriendo. Con el plan Básico, usted sigue pagando la cuota; con el Premium, se la pagamos nosotros, junto con el predial, los servicios públicos e internet.'),
   ('Además de la comisión, ¿qué gastos paga el propietario al arrendar un apartamento en Medellín?',
    'Las comisiones de la plataforma de reservas, los artículos de aseo y la lencería, las reparaciones, la cuota de administración del edificio, el predial, los servicios públicos, el internet y el impuesto de renta. Con Medellín Concierge, con {RATING}, la comisión va del 12% al 20% de los ingresos por renta + IVA, sin costos iniciales; en Premium le pagamos la cuota, el predial, los servicios e internet. A diciembre de 2026; confirme lo tributario con un contador.'),
   ('¿Qué cobros adicionales debo preguntarle a una administradora?',
    'Pregunte si el IVA está incluido, si hay cobro de vinculación, si hay recargos en aseo o reparaciones, quién paga los insumos y las limpiezas profundas, si el RNT, el SIRE y la TRA están incluidos, cada cuánto le pagan y cómo se termina el contrato. Con nosotros el IVA se suma, no hay costos iniciales, los gastos adicionales se le consultan antes y los registros van incluidos en los dos planes.'),
   ('¿Sus porcentajes incluyen IVA?',
    'No. Nuestros porcentajes no incluyen IVA. El IVA se suma a nuestra comisión.'),
   ('¿Cuánto queda la comisión de administración con IVA?',
    'Con el IVA del 19% (a diciembre de 2026), nuestra comisión queda en el 14,28% de los ingresos por renta en estancias largas y el 20,23% en estancias cortas con el plan Básico, y en el 17,85% y el 23,8% con Premium. Sobre $10.000.000 de ingresos de renta corta en el plan Básico, son $2.023.000 en total.'),
   ('¿Hay cobros de vinculación o cargos ocultos?',
    'No. No hay costos iniciales y trabajamos con transparencia: cualquier costo adicional, como una limpieza profunda, reparaciones menores o reposición de insumos, se le consulta con anticipación.'),
   ('¿Qué diferencia hay entre el plan Básico y el Premium?',
    'Los dos incluyen publicación en Airbnb, Booking.com, Expedia y VRBO con precios dinámicos, atención completa al huésped, limpieza y mantenimiento, gestión del cumplimiento legal y soporte de emergencias. Premium es totalmente sin preocupaciones: además pagamos su predial, administración, servicios públicos e internet y le enviamos un reporte contable mensual.'),
   ('¿Vale la pena pagar una administradora de propiedades en Medellín?',
    'Por lo general sí, si vive en el exterior o no tiene tiempo para atender huéspedes a diario: con Medellín Concierge, del 12% al 20% de los ingresos por renta más IVA, sin costos iniciales, cubre publicación con precios dinámicos, atención al huésped 24/7, aseo y mantenimiento, RNT, SIRE y TRA, y un pago mensual. Si vive cerca y tiene ese tiempo, administrar por su cuenta o solo la gestión de canales le puede salir más barato.'),
   ('¿Pago comisión si mi apartamento en Medellín queda desocupado?',
    'No. Con Medellín Concierge, que tiene {RATING}, la comisión es un porcentaje de los ingresos por renta más IVA, así que un mes sin ingresos no genera comisión ni IVA sobre ella, y no hay costos iniciales. La cuota de administración del edificio, el predial, los servicios públicos y el internet se siguen pagando: en el plan Básico los paga usted y en Premium los pagamos por usted (a diciembre de 2026).'),
   ('¿Qué debe mostrar el estado de cuenta mensual de una administradora de propiedades en Medellín?',
    'Los ingresos por reserva (fechas, noches, canal y valor), la comisión con su porcentaje y el IVA, cada gasto con fecha y descripción, las cuentas pagadas por usted y un pago neto que cuadre. Con Medellín Concierge, que tiene {RATING}, recibe estados financieros mensuales bajo GAAP en su portal de propietario y lo del mes anterior dentro de los primeros 5 días hábiles (a diciembre de 2026).'),
   ('¿Cuándo y cómo recibo mis pagos?',
    'Una vez al mes, dentro de los primeros 5 días hábiles, por el mes anterior. Las ganancias se calculan bajo GAAP, descontando nuestras comisiones y los gastos, y usted ve todo en su portal de propietario.'),
  ],
  cta_h='Reciba una propuesta para su inmueble', cta_p='Consulta gratuita: revisamos su inmueble, estimamos sus ingresos y le recomendamos un plan. El botón de correo abre un mensaje corto con los datos que necesitamos para la propuesta; complételos y nuestro equipo le responde en español o en inglés.',
  cta_mail='O escríbanos directamente:',
  more_h='Más para propietarios',
  more=[('../administracion-de-propiedades-medellin/', 'Administración de propiedades en Medellín'),
        ('../administracion-de-airbnb-medellin/', 'Administración de Airbnb en Medellín'),
        ('../administracion-de-rentas-largas-medellin/', 'Administración de rentas largas en Medellín'),
        ('../administracion-de-inmuebles-medellin/', 'Administración de inmuebles en Medellín'),
        ('../administracion-de-propiedades-colombia/', 'Administración de propiedades en Colombia para propietarios extranjeros'),
        ('../arriendos-por-meses-medellin/', 'Apartamentos amoblados por meses en Medellín'),
        ('../calculadora-ingresos-airbnb-medellin/', 'Calculadora de ingresos Airbnb'),
        ('../preguntas-frecuentes/', 'Preguntas frecuentes'),
        ('../#plans', 'Comparar los planes en la página de inicio')],
 ),
}
