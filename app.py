import json
import os
from flask import Flask, jsonify, render_template, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bilgi-oyunu-gizli-anahtar-2026")

VARSAYILAN_SORULAR = [
    {
        "soru": "Halkalarıyla ünlü gezegen hangisidir?",
        "secenekler": ["Satürn", "Venüs", "Neptün", "Uranüs"],
        "cevap": "Satürn",
    },
    {
        "soru": "Türkiye'nin başkenti neresidir?",
        "secenekler": ["İstanbul", "Ankara", "İzmir", "Bursa"],
        "cevap": "Ankara",
    },
    {
        "soru": "Suyun kimyasal formülü nedir?",
        "secenekler": ["CO2", "H2O", "NaCl", "O2"],
        "cevap": "H2O",
    },
]


def sorulari_yukle():
    dosya_yolu = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sorular.json")
    if os.path.exists(dosya_yolu):
        try:
            with open(dosya_yolu, "r", encoding="utf-8") as f:
                veri = json.load(f)
            if isinstance(veri, dict) and isinstance(veri.get("sorular"), list):
                return veri["sorular"]
            if isinstance(veri, list) and len(veri) > 0:
                return veri
        except Exception:
            pass
    return VARSAYILAN_SORULAR


def oyunu_sifirla():
    session["can"] = 3
    session["puan"] = 0
    session["soru_index"] = 0


@app.route("/")
def ana_sayfa():
    if "can" not in session:
        oyunu_sifirla()
    return render_template("index.html")


@app.route("/sorular")
def sorular_getir():
    if "can" not in session:
        oyunu_sifirla()
    sorular = sorulari_yukle()
    return jsonify(
        {
            "sorular": sorular,
            "can": session.get("can", 3),
            "puan": session.get("puan", 0),
            "soru_index": session.get("soru_index", 0),
        }
    )


@app.route("/can-azalt", methods=["POST"])
@app.route("/can", methods=["POST"])
def can_azalt():
    if "can" not in session:
        oyunu_sifirla()
    mevcut_can = session.get("can", 3)
    yeni_can = max(0, mevcut_can - 1)
    session["can"] = yeni_can
    return jsonify({"can": yeni_can, "oyun_bitti": yeni_can <= 0})


@app.route("/sifirla", methods=["POST"])
def sifirla():
    oyunu_sifirla()
    return jsonify(
        {
            "can": session["can"],
            "puan": session["puan"],
            "soru_index": session["soru_index"],
        }
    )


@app.route("/cevapla", methods=["POST"])
def cevapla():
    if "can" not in session:
        oyunu_sifirla()

    veri = request.get_json(silent=True) or {}
    secilen = veri.get("secilen")
    sorular = sorulari_yukle()
    idx = veri.get("soru_index", session.get("soru_index", 0))

    if not isinstance(idx, int) or idx < 0 or idx >= len(sorular):
        return jsonify(
            {
                "dogru": False,
                "can": session.get("can", 3),
                "puan": session.get("puan", 0),
                "oyun_bitti": session.get("can", 3) <= 0,
            }
        )

    dogru_cevap = sorular[idx].get("cevap") or sorular[idx].get("answer")
    dogru_mu = secilen == dogru_cevap

    if dogru_mu:
        session["puan"] = session.get("puan", 0) + 10
    else:
        session["can"] = max(0, session.get("can", 3) - 1)

    session["soru_index"] = idx + 1

    return jsonify(
        {
            "dogru": dogru_mu,
            "dogru_cevap": dogru_cevap,
            "can": session["can"],
            "puan": session["puan"],
            "soru_index": session["soru_index"],
            "oyun_bitti": session["can"] <= 0 or session["soru_index"] >= len(sorular),
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
