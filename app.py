
# PharmaChain — Blockchain Medicine Tracking System


from flask import Flask, request, jsonify, send_file, render_template_string
from flask_cors import CORS
import os

from blockchain import Blockchain
from storage import save_blockchain, load_blockchain, get_blockchain_stats
from qr_generator import generate_qr, get_qr_path, qr_exists

# ── App Setup ─────────────────────────────────────────────────
app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Load blockchain on startup — uses Member 5's storage.py
bc = load_blockchain()
print(f"PharmaChain started — {len(bc.chain)} blocks loaded")

# ── HOME ──────────────────────────────────────────────────────
@app.route('/')
def home():
    return app.send_static_file('index.html')

# ── REGISTER MEDICINE ─────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data received"}), 400

        # Validate required fields
        required = ['medicine', 'batch', 'manufacturer']
        for field in required:
            if field not in data or str(data[field]).strip() == '':
                return jsonify({
                    "success": False,
                    "message": f"Missing field: {field}"
                }), 400

        # Call Member 4's blockchain method
        result = bc.register_medicine(
            name        = data['medicine'],
            batch       = data['batch'],
            mfg_date    = data.get('mfg_date', 'N/A'),
            expiry      = data.get('expiry', 'N/A'),
            manufacturer= data['manufacturer']
        )

        # Save blockchain — Member 5's storage function
        save_blockchain(bc)

        # Generate QR code — Member 5's QR function
        generate_qr(result['medicine_id'])

        return jsonify(result), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── VERIFY MEDICINE ───────────────────────────────────────────
@app.route('/api/verify/<medicine_id>', methods=['GET'])
def verify(medicine_id):
    try:
        if not medicine_id or medicine_id.strip() == '':
            return jsonify({
                "success": False,
                "message": "No medicine ID provided"
            }), 400

        # Call Member 4's verify method
        result = bc.verify_medicine(medicine_id)
        return jsonify(result), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

 
@app.route('/api/expiry/<medicine_id>', methods=['GET'])
def check_expiry(medicine_id):
    try:
        result = bc.check_expiry(medicine_id)
        return jsonify({"success": True, "expiry_check": result}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    
    
# ── UPDATE SUPPLY CHAIN ───────────────────────────────────────
@app.route('/api/update', methods=['POST'])
def update():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data received"}), 400

        # Validate required fields
        required = ['medicine_id', 'stage', 'location', 'handler']
        for field in required:
            if field not in data or str(data[field]).strip() == '':
                return jsonify({
                    "success": False,
                    "message": f"Missing field: {field}"
                }), 400

        # Call Member 4's update method
        result = bc.update_supply_chain(
            medicine_id = data['medicine_id'],
            stage       = data['stage'],
            location    = data['location'],
            handler     = data['handler']
        )

        # Save after every update
        if result['success']:
            save_blockchain(bc)

        return jsonify(result), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── INTEGRITY CHECK ───────────────────────────────────────────
@app.route('/api/integrity', methods=['GET'])
def integrity():
    try:
        is_valid = bc.is_chain_valid()
        return jsonify({
            "success": True,
            "valid"  : is_valid,
            "message": "Blockchain is VALID and INTACT" if is_valid
                       else "TAMPERING DETECTED — blockchain integrity failed",
            "total_blocks": len(bc.chain)
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── SERVE QR CODE IMAGE ───────────────────────────────────────
@app.route('/api/qr/<medicine_id>', methods=['GET'])
def get_qr(medicine_id):
    try:
        # Generate if missing
        if not qr_exists(medicine_id):
            generate_qr(medicine_id)

        path = get_qr_path(medicine_id)
        if path:
            return send_file(path, mimetype='image/png')

        return jsonify({"success": False, "message": "QR not found"}), 404

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── DASHBOARD STATS ───────────────────────────────────────────
@app.route('/api/stats', methods=['GET'])
def stats():
    try:
        data = get_blockchain_stats(bc)
        data['chain_valid'] = bc.is_chain_valid()
        return jsonify({"success": True, "stats": data}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── FULL CHAIN EXPLORER ───────────────────────────────────────
@app.route('/api/chain', methods=['GET'])
def full_chain():
    try:
        return jsonify({
            "success": True,
            "chain"  : bc.to_dict(),
            "length" : len(bc.chain)
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ── SERVE STATIC HTML FILES ───────────────────────────────────
@app.route('/<path:filename>')
def serve_file(filename):
    return app.send_static_file(filename)


# ── START SERVER ──────────────────────────────────────────────
if __name__ == '__main__':
    print("\n" + "="*50)
    print("  PharmaChain Flask Server")
    print("  https://th304fk7-5000.inc1.devtunnels.ms/")
    print("="*50 + "\n")
    app.run(debug=True, port=5000, host='0.0.0.0')