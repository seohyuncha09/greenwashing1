from flask import Flask, jsonify, render_template, request
import json
import os
from main import run_custom_claim

# DESIGN INTENT: This Flask backend serves as a thin presentation layer bridging 
# the Python pipeline to the Vanilla JS frontend. 
# It intentionally keeps no state and uses simple REST endpoints to serve either 
# cached JSONL results (quota-free mode) or trigger live Python runs (custom claim mode).

app = Flask(__name__)

def load_jsonl(filename):
    data = []
    if os.path.exists(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
            # Handle potential literal '\n' characters if they were written improperly
            lines = content.replace('\\n', '\n').split('\n')
            for line in lines:
                if line.strip():
                    data.append(json.loads(line))
    return data

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/cases')
def get_cases():
    return jsonify([
        {"id": "A", "name": "Case A (Northwind Apparel)"},
        {"id": "B", "name": "Case B (Helios Foods)"},
        {"id": "C", "name": "Case C (The Pile)"},
        {"id": "compact", "name": "Compact Cases (Fast)"}
    ])

@app.route('/api/results/<case_id>')
def get_results(case_id):
    if case_id == 'compact':
        data = load_jsonl('results_compact.jsonl')
        return jsonify(data)
    else:
        data = load_jsonl('results_long.jsonl')
        filtered = [item for item in data if str(item.get('case_id', '')).startswith(case_id)]
        return jsonify(filtered)

@app.route('/api/analyze', methods=['POST'])
def analyze_custom():
    data = request.json
    claim = data.get('claim')
    case_id = data.get('case_id')
    
    if not claim or not case_id:
        return jsonify({"error": "Missing claim or case_id"}), 400
        
    evidence_map = {
        "A": ["caseA_1_sustainability_report.pdf", "caseA_2_gots_certificate.pdf", "caseA_3_paperboard_certificate.pdf"],
        "B": ["caseB_1_ceo_letter.pdf", "caseB_2_audited_inventory.pdf", "caseB_3_energy_summary.pdf"],
        "C": ["caseC_1_employee_handbook.pdf", "caseC_2_logistics_report.pdf", "caseC_3_supplier_email_thread.pdf", "caseC_4_marketing_calendar.pdf"]
    }
    
    docs = evidence_map.get(case_id)
    if not docs:
        return jsonify({"error": "Invalid case_id (Must be A, B, or C)"}), 400
        
    try:
        result = run_custom_claim(claim, docs)
        return jsonify([result])
    except Exception as e:
        if "429" in str(e) or "quota" in str(e).lower() or "ResourceExhausted" in str(e):
            return jsonify({"error": "Quota Exceeded: You have reached the free-tier Gemini API limit. Please try again later."}), 429
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
