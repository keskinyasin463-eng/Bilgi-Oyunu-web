import json
import os
import random
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

SORU_DOSYASI = os.path.join(os.path.dirname(__file__), "sorular.json")

with open(SORU_DOSYASI, "r", encoding="utf-8") as f:
    SORULAR = json.load(f)

SAYFA_HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Kültür Kartları (1500 Soru)</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      background: #f3f4f6;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      margin: 0;
    }
    .kart {
      background: white;
      padding: 28px;
      border-radius: 16px;
      box-shadow: 0 10px 25px rgba(0,0,0,0.08);
      max-width: 480px;
      width: 100%;
    }
    .ust {
      display: flex;
      justify-content: space-between;
      font-size: 14px;
      color: #6b7280;
      margin-bottom: 12px;
    }
    h2 {
      margin: 0 0 20px 0;
      font-size: 19px;
      color: #111827;
    }
    .secenek {
      display: block;
      width: 100%;
      text-align: left;
      padding: 12px 16px;
      margin-bottom: 10px;
      border: 2px solid #e5e7eb;
      border-radius: 10px;
      background: #fff;
      font-size: 15px;
      cursor: pointer;
    }
    .secenek:hover {
      border-color: #2563eb;
      background: #eff6ff;
    }
    .dogru {
      background: #dcfce7 !important;
      border-color: #16a34a !important;
    }
    .yanlis {
      background: #fee2e2 !important;
      border-color: #dc2626 !important;
    }
    #sonraki {
      margin-top: 12px;
      padding: 10px 18px;
      border: none;
      border-radius: 10px;
      background: #2563eb;
      color: white;
      font-size: 15px;
      cursor: pointer;
      display: none;
    }
  </style>
</head>
<body>
  <div class="kart">
    <div class="ust">
      <span id="sayac">Kart #1</span>
      <span id="puan">Puan: 0</span>
    </div>
    <h2 id="soru-metni">Yükleniyor...</h2>
    <div id="secenekler"></div>
    <button id="sonraki" onclick="yeniSoru()">Sonraki Kart</button>
  </div>

  <script>
    let puan = 0;
    let soruNo = 0;
    let aktifSoru = null;
    let sorulanIdler = [];

    async function yeniSoru() {
      document.getElementById("sonraki").style.display = "none";
      const haricParam = sorulanIdler.length > 0 ? `?haric=${sorulanIdler.join(",")}` : "";
      const res = await fetch("/api/soru" + haricParam);
      aktifSoru = await res.json();

      if (aktifSoru.tur_bitti) {
        sorulanIdler = [];
      }
      sorulanIdler.push(aktifSoru.id);

      soruNo += 1;
      document.getElementById("sayac").innerText = "Kart #" + soruNo;
      document.getElementById("soru-metni").innerText = aktifSoru.soru;

      const kutu = document.getElementById("secenekler");
      kutu.innerHTML = "";

      aktifSoru.secenekler.forEach(sec => {
        const btn = document.createElement("button");
        btn.className = "secenek";
        btn.innerText = sec;
        btn.onclick = () => kontrolEt(btn, sec);
        kutu.appendChild(btn);
      });
    }

    async function kontrolEt(buton, secilen) {
      const tumButonlar = document.querySelectorAll(".secenek");
      tumButonlar.forEach(b => b.disabled = true);

      const res = await fetch("/api/cevapla", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: aktifSoru.id, secilen: secilen })
      });
      const veri = await res.json();

      if (veri.dogru_mu) {
        buton.classList.add("dogru");
        puan += 10;
        document.getElementById("puan").innerText = "Puan: " + puan;
      } else {
        buton.classList.add("yanlis");
        tumButonlar.forEach(b => {
          if (b.innerText === veri.dogru_cevap) {
            b.classList.add("dogru");
          }
        });
      }

      document.getElementById("sonraki").style.display = "inline-block";
    }

    yeniSoru();
  </script>
</body>
</html>
"""

@app.route("/")
def ana_sayfa():
    return render_template_string(SAYFA_HTML)

@app.route("/api/soru")
def soru_getir():
    haric_raw = request.args.get("haric", "")
    haric_set = {int(x) for x in haric_raw.split(",") if x.isdigit()}
    musait_idler = [i for i in range(len(SORULAR)) if i not in haric_set]

    tur_bitti = False
    if not musait_idler:
        musait_idler = list(range(len(SORULAR)))
        tur_bitti = True

    idx = random.choice(musait_idler)
    secenekler = SORULAR[idx]["secenekler"][:]
    random.shuffle(secenekler)
    return jsonify({
        "id": idx,
        "soru": SORULAR[idx]["soru"],
        "secenekler": secenekler,
        "tur_bitti": tur_bitti
    })

@app.route("/api/cevapla", methods=["POST"])
def cevap_kontrol():
    gelen = request.get_json()
    idx = gelen.get("id")
    secilen = gelen.get("secilen")
    dogru_cevap = SORULAR[idx]["dogru"]
    return jsonify({
        "dogru_mu": secilen == dogru_cevap,
        "dogru_cevap": dogru_cevap
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)