# ROOTSENSE AI Architecture

- **Backend**: FastAPI, SQLAlchemy (SQLite default, PostgreSQL optional), LangGraph `StateGraph` (13 specialized agents), Scikit-learn (Isolation Forest + Z-score + threshold detection), NetworkX (dependency topology & blast radius), ReportLab (PDF export), WebSockets (`/ws/live`).
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, React Flow, Lucide Icons.
- **13 Domains**:
  - Primary: IT & Software Operations, Banking & Financial Operations, Manufacturing Operations.
  - Secondary: Healthcare Operations (facility infrastructure only), Agriculture, Energy & Utilities, Logistics & Supply Chain, Telecom, Smart Cities, Water Management, Smart Buildings, Education Systems, Aviation Operations.
