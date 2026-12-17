INVESTWISE AI — MULTI-PAGE FRONTEND
===================================

Pages:
- index.html             Overview
- profile.html           My Profile
- risk.html              Risk Assessment
- recommendations.html  Product education
- predictions.html       Investment growth scenarios calculator
- portfolio.html         Portfolio tracker
- messages.html          Local demo message inbox
- reports.html           Printable financial summary
- settings.html          Settings and clear demo data

Run:
1. Extract the ZIP.
2. Open this folder in VS Code.
3. Open index.html with VS Code Live Server.
4. Navigate using the sidebar.

Notes:
- Pages are separate HTML files and share css/style.css and js/app.js.
- Profile, risk answers, holdings, messages and settings persist in browser localStorage.
- Chart.js is loaded from a CDN, so internet is needed for charts.
- This is a functional front-end prototype, NOT a secure production application.
- There is no real authentication, multi-user database, CA account, real messaging, payment integration, or ML model yet.
- Investment calculator uses assumed constant annual rates, not forecasts. It ignores taxes, fees, inflation and market variability.
