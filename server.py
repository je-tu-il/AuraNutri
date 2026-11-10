# -*- coding: utf-8 -*-
"""
Serveur Web AURA Nutraceutics - Version 2.0
- Consultation Conversationnelle Haute Précision (Dr. Vance IA)
- Navigation dans l'Arbre Thérapeutique & Catalogue Exhaustif
- Diagnostic Multi-Sélection & Prescription Sur-Mesure
"""
import http.server
import socketserver
import os
import sys
import json
import urllib.request
import itertools
import base64
import binascii

sys.stdout.reconfigure(encoding='utf-8')

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(DIRECTORY, "products_catalog.json")

# Chargement du catalogue de produits
PRODUCTS_DATA = {"categories_tree": [], "products": []}
if os.path.exists(CATALOG_PATH):
    try:
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            PRODUCTS_DATA = json.load(f)
            print(f"[*] Catalogue chargé : {len(PRODUCTS_DATA.get('products', []))} produits dans {len(PRODUCTS_DATA.get('categories_tree', []))} catégories.")
    except Exception as e:
        print(f"[!] Erreur chargement catalogue : {e}")

# Clés Google Gemini (redondance)
GEMINI_KEYS = [
    "AQ.Ab8RN6KlJXPmg_2BfCfDwFyfOxIcp_gomojdrtMm3o44GK27_g",
    "AQ.Ab8RN6LGHulf17zwOVx7FATaQI6uH3KaAUFc2SiVZIKoQ8u37w"
]
KEY_CYCLE = itertools.cycle(GEMINI_KEYS)

def call_gemini(prompt, is_json=False, max_tokens=1000):
    models = ['gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-3.1-flash-lite']
    for _ in range(len(GEMINI_KEYS)):
        api_key = next(KEY_CYCLE)
        for model in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            if is_json:
                payload["generationConfig"] = {
                    "response_mime_type": "application/json",
                    "temperature": 0.2,
                    "maxOutputTokens": max_tokens
                }
            else:
                payload["generationConfig"] = {
                    "temperature": 0.4,
                    "maxOutputTokens": max_tokens
                }
            
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key}
            )
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                    text = data['candidates'][0]['content']['parts'][0]['text'].strip()
                    if text:
                        return text
            except Exception:
                continue
    return None

def transcribe_audio(audio_b64, mime_type="audio/webm"):
    for _ in range(len(GEMINI_KEYS)):
        api_key = next(KEY_CYCLE)
        model = os.environ.get("GEMINI_AUDIO_MODEL", "gemini-3.8-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "contents": [{
                "parts": [
                    {"inline_data": {"mime_type": mime_type.split(';')[0], "data": audio_b64}},
                    {"text": "Transcris mot à mot en français ce qui est dit dans cet enregistrement audio. Renvoie UNIQUEMENT le texte transcrit brut, sans guillemets ni commentaire. Si aucun mot n'est audible, renvoie une chaîne vide."}
                ]
            }]
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key}
        )
        try:
            with urllib.request.urlopen(req, timeout=14) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                text = data['candidates'][0]['content']['parts'][0]['text'].strip()
                return text if text and 'SILENCE' not in text.upper() else ""
        except Exception:
            continue
    return None


def find_products_by_ids(ids):
    prods = []
    prod_map = {p['id']: p for p in PRODUCTS_DATA.get('products', [])}
    for pid in ids:
        if pid in prod_map:
            prods.append(prod_map[pid])
    return prods

def generate_fallback_chat(user_msg, answers, notes):
    msg_l = user_msg.lower()
    reply = "Je vous écoute avec attention. Précisez-moi vos symptômes pour que j'oriente notre protocole :"
    rec_ids = []
    question = None
    
    if any(k in msg_l for k in ['sommeil', 'nuit', 'reveil', 'réveil', 'dort', 'dormir', 'insomnie']):
        reply = "Le sommeil dépend de l'équilibre magnésien et du pic de cortisol. Pour cibler le bon actif, précisons vos symptômes :"
        rec_ids = ['magnesium-albion', 'melatonine-chrono']
        question = {
            "title": "Précisons votre profil de sommeil",
            "subtitle": "Cochez une ou plusieurs cases qui vous correspondent :",
            "options": [
                {"id": "reveil_4h", "label": "🌙 Réveils nocturnes vers 3h-5h du matin"},
                {"id": "endormissement_long", "label": "⏱️ Difficulté d'endormissement (> 30 min)"},
                {"id": "sommeil_agite", "label": "⚡ Sommeil agité ou réveil avec sensation d'épuisement"},
                {"id": "cafe_aprem", "label": "☕ Consommation de café ou thé après 14h"}
            ]
        }
    elif any(k in msg_l for k in ['fatigue', 'energie', 'énergie', 'coup de barre', 'épuisé', 'pompe']):
        reply = "Les baisses de vitalité traduisent un ralentissement mitochondrial ou des fluctuations d'insuline. Précisons votre rythme :"
        rec_ids = ['coq10-kaneka', 'rhodiola-steppes']
        question = {
            "title": "Précisons vos baisses d'énergie",
            "subtitle": "Sélectionnez vos manifestations principales :",
            "options": [
                {"id": "coup_14h", "label": "⚡ Coup de barre violent vers 14h-16h"},
                {"id": "brouillard_matin", "label": "🌫️ Réveil difficile & brouillard mental matinal"},
                {"id": "apres_repas", "label": "🍽️ Lourdeur ou somnolence immédiate après le déjeuner"},
                {"id": "fatigue_nerveuse", "label": "🔋 Fatigue permanente dès le milieu de semaine"}
            ]
        }
    elif any(k in msg_l for k in ['stress', 'angoisse', 'anxiete', 'anxiété', 'nerveux', 'charge mentale']):
        reply = "Sous stress prolongé, les surrénales s'épuisent et le magnésium cellulaire chute. Précisons vos signes physiques :"
        rec_ids = ['ashwagandha-ksm66', 'magnesium-albion']
        question = {
            "title": "Précisons vos manifestations de stress",
            "subtitle": "Cochez ce qui s'applique à votre quotidien :",
            "options": [
                {"id": "rumination", "label": "🧠 Pensées incessantes et cerveau en ébullition le soir"},
                {"id": "tensions_nuque", "label": "💆 Tensions musculaires (trapèzes, nuque, mâchoire serrée)"},
                {"id": "irritabilite", "label": "⚡ Baisse de patience et irritabilité rapide"},
                {"id": "oppression", "label": "🫀 Sensation d'oppression thoracique passagère"}
            ]
        }
    elif any(k in msg_l for k in ['ventre', 'digestion', 'ballonnement', 'gaz', 'intestin', 'lente']):
        reply = "Des ballonnements et une digestion lourde révèlent souvent une dysbiose ou une porosité de la muqueuse intestinale :"
        rec_ids = ['synbiotiques-50m', 'digezyme-complex']
        question = {
            "title": "Précisons vos sensibilités digestives",
            "subtitle": "Cochez vos symptômes principaux :",
            "options": [
                {"id": "ballonnement_immediat", "label": "🎈 Ventre gonflé immédiatement après les repas"},
                {"id": "transit_lent", "label": "⏳ Transit ralenti ou irrégulier"},
                {"id": "intolerance_gluten_lactose", "label": "🥛 Sensibilité aux produits laitiers ou au gluten"},
                {"id": "reflux_acidite", "label": "🔥 Remontées acides ou sensibilité gastrique"}
            ]
        }
    elif any(k in msg_l for k in ['sport', 'muscu', 'courbature', 'crampe', 'course']):
        reply = "Pour la performance et la régénération tissulaire, voici les points clés à préciser :"
        rec_ids = ['electrolytes-pro', 'magnesium-albion']
        question = {
            "title": "Précisons vos besoins physiques & sportifs",
            "subtitle": "Cochez vos priorités :",
            "options": [
                {"id": "crampes_effort", "label": "⚡ Crampes musculaires nocturnes ou à l'effort"},
                {"id": "courbatures_longues", "label": "🩹 Courbatures tenaces persistant plus de 48h"},
                {"id": "tendons_raides", "label": "🦴 Raideurs articulaires ou tendineuses"},
                {"id": "effort_intense", "label": "🏃 3 à 5 séances sportives intenses par semaine"}
            ]
        }
    else:
        rec_ids = ['magnesium-albion']
        question = {
            "title": "Quels axes souhaitez-vous réguler en priorité ?",
            "subtitle": "Cochez une ou plusieurs cases pour que je vous oriente :",
            "options": [
                {"id": "axe_sommeil", "label": "🌙 Sommeil réparateur & fin des réveils"},
                {"id": "axe_energie", "label": "⚡ Énergie constante & clarté d'esprit"},
                {"id": "axe_stress", "label": "⚖️ Sérénité nerveuse & baisse du cortisol"},
                {"id": "axe_digestion", "label": "🌱 Confort digestif & flore intestinale"},
                {"id": "axe_sport", "label": "🏃 Performance & récupération musculaire"}
            ]
        }
        
    return {
        "reply": reply,
        "question": question,
        "recommended_products": rec_ids,
        "suggested_followups": [
            "Pourquoi ces compléments sont-ils synergiques ?",
        ]
    }

def generate_fallback_analysis(answers, notes):
    # Gestion multi-sélection
    goals = answers.get('goal', ['sleep'])
    if isinstance(goals, str):
        goals = [goals]
    
    selected_pids = []
    
    if any('sleep' in g or 'sommeil' in g for g in goals):
        selected_pids.extend(['magnesium-albion', 'melatonine-chrono'])
    if any('stress' in g for g in goals):
        selected_pids.append('ashwagandha-ksm66')
    if any('energy' in g or 'fatigue' in g for g in goals):
        selected_pids.append('coq10-kaneka')
    if any('gut' in g or 'digestion' in g for g in goals):
        selected_pids.extend(['synbiotiques-50m', 'digezyme-complex'])
    if any('sport' in g for g in goals):
        selected_pids.append('electrolytes-pro')
    if any('longevity' in g or 'immunite' in g for g in goals):
        selected_pids.append('vitamined3-k2')
        
    if not selected_pids:
        selected_pids = ['magnesium-albion', 'ashwagandha-ksm66', 'omega3-epax', 'synbiotiques-50m']
        
    # Limiter à 4 ou 5 produits uniques
    unique_ids = list(dict.fromkeys(selected_pids))[:5]
    prods = find_products_by_ids(unique_ids)
    
    actives = []
    total_price = 0
    for p in prods:
        total_price += p.get('price_eur', 25.0)
        c0 = p.get('components', [{}])[0]
        actives.append({
            "id": p['id'],
            "name": p['name'],
            "dosage": c0.get('dosage', 'Dosage clinique'),
            "timing": p.get('timing', 'Matin au repas'),
            "reason": p.get('utilities', ['Soutien ciblé'])[0],
            "price_eur": p.get('price_eur', 0)
        })
        
    formula_title = "Protocole Synergique Personnalisé AURA"
    if 'sleep' in goals:
        formula_title = "Protocole Sommeil Profond & Équilibre Cortisolique"
    elif 'stress' in goals:
        formula_title = "Protocole Résilience Nerveuse & Sérénité Surrénalienne"
    elif 'energy' in goals:
        formula_title = "Protocole Énergie Cellulaire & Clarté Cognitive"
        
    return {
        "formula_title": formula_title,
        "archetype": "Profil Multi-Factoriel Actif",
        "diagnosis": "Votre bilan met en évidence un besoin de soutien croisé sur la sphère neuro-végétative et le métabolisme cellulaire.",
        "precision_impact": f"Formulation calibrée selon vos {len(goals)} priorités et vos spécificités personnelles.",
        "actives": actives,
        "total_price_eur": round(total_price, 2),
        "pack_discount_price_eur": round(total_price * 0.82, 2), # 18% de remise pack synergie
        "routine_advice": "Prenez les gélules énergisantes et digestives le matin avec votre premier repas, et les actifs apaisants (magnésium, mélatonine) 30 min avant le coucher."
    }

class AuraRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        if self.path == '/api/catalog':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(PRODUCTS_DATA, ensure_ascii=False).encode('utf-8'))
            return
        elif self.path.startswith('/api/product'):
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            pid = params.get('id', [''])[0]
            prod = next((p for p in PRODUCTS_DATA.get('products', []) if p['id'] == pid), None)
            if prod:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(prod, ensure_ascii=False).encode('utf-8'))
            else:
                self.send_response(404)
                self.end_headers()
            return
        return super().do_GET()

    def do_POST(self):
        if self.path == '/api/chat':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            try:
                data = json.loads(body)
            except Exception:
                self.send_response(400)
                self.end_headers()
                return

            user_message = data.get('message', '').strip()
            history = data.get('history', [])
            answers = data.get('answers', {})
            notes = data.get('notes', '')

            # Contexte produit compact pour l'IA
            products_summary = []
            for p in PRODUCTS_DATA.get('products', []):
                products_summary.append(
                    f"- ID: {p['id']} | {p['name']} | Prix: {p['price_eur']}€ | Timing: {p['timing']} | "
                    f"Composants: {', '.join([c['name'] + ' (' + c['dosage'] + ')' for c in p['components']])} | "
                    f"Utilités: {'; '.join(p['utilities'])}"
                )
            catalog_str = "\n".join(products_summary)

            system_prompt = (
                "Tu es le Dr. Vance, micronutritionniste clinique émérite et conseiller expert chez AURA Nutraceutics.\n"
                "Ton rôle est d'accueillir et de GUIDER le patient dès le début avec bienveillance, clarté et rigueur.\n"
                "La consultation interactive est le coeur de l'expérience.\n\n"
                "RÈGLES MAJEURES :\n"
                "1. Si les besoins du patient méritent d'être creusés, POSE-LUI UNE QUESTION CLINIQUE CIBLÉE avec 3 à 5 CHOIX MULTIPLES (cases à cocher).\n"
                "2. Explique toujours la cause physiologique (axe cortisol, mitochondries, neurotransmetteurs, muqueuse intestinale).\n"
                "3. Navigue dans le catalogue officiel AURA ci-dessous et recommande les 1 à 3 produits les plus pertinents dès que possible.\n"
                "4. Ta voix sera lue par synthèse vocale : fais des phrases orales naturelles, chaleureuses et concises (2 à 3 phrases claires).\n\n"
                f"CATALOGUE OFFICIEL DES COMPLÉMENTS AURA :\n{catalog_str}\n\n"
                "FORMAT DE RÉPONSE OBLIGATOIRE (JSON STRICT) :\n"
                "{\n"
                '  "reply": "Ta réponse orale chaleureuse et clinique prête à être lue à voix haute.",\n'
                '  "question": {\n'
                '    "title": "Titre court de la question (ex: Précisons votre sommeil)",\n'
                '    "subtitle": "Cochez une ou plusieurs cases :",\n'
                '    "options": [\n'
                '      {"id": "opt_1", "label": "Option ou symptôme 1"},\n'
                '      {"id": "opt_2", "label": "Option ou symptôme 2"}\n'
                '    ]\n'
                '  },\n'
                '  "recommended_product_ids": ["id-produit-1", "id-produit-2"],\n'
                '  "suggested_followups": ["Question ou relance 1", "Question 2"]\n'
                "}\n"
                "Si aucune question à cases n'est nécessaire à ce stade, mets \"question\": null."
            )

            context_str = f"Réponses du questionnaire sélectionnées par le patient : {json.dumps(answers, ensure_ascii=False)}\n"
            if notes:
                context_str += f"Précisions libres / antécédents du patient : {notes}\n"

            # Formater l'historique
            history_lines = []
            for h in history[-6:]: # 6 derniers tours
                role = "Patient" if h.get('role') == 'user' else "Dr. Vance"
                history_lines.append(f"{role}: {h.get('content', '')}")
            history_str = "\n".join(history_lines)

            full_prompt = (
                f"{system_prompt}\n\n"
                f"--- CONTEXTE PATIENT ---\n{context_str}\n"
                f"--- HISTORIQUE RÉCENT ---\n{history_str}\n\n"
                f"Patient : {user_message}\n\n"
                "Dr. Vance (JSON) :"
            )

            raw_json = call_gemini(full_prompt, is_json=True, max_tokens=700)
            result = None
            if raw_json:
                try:
                    result = json.loads(raw_json)
                except Exception:
                    pass

            if not result or 'reply' not in result:
                result = generate_fallback_chat(user_message, answers, notes)

            # Enrichir les produits recommandés avec leurs détails
            rec_ids = result.get('recommended_product_ids', result.get('recommended_products', []))
            enriched_prods = find_products_by_ids(rec_ids)

            response_data = {
                "reply": result.get('reply', ''),
                "question": result.get('question'),
                "recommended_products": enriched_prods,
                "suggested_followups": result.get('suggested_followups', [])
            }

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
            return

        elif self.path == '/api/analyze':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            try:
                data = json.loads(body)
            except Exception:
                self.send_response(400)
                self.end_headers()
                return

            answers = data.get('answers', {})
            notes = data.get('notes', '').strip()

            products_catalog_short = []
            for p in PRODUCTS_DATA.get('products', []):
                products_catalog_short.append(
                    f"ID: {p['id']} | {p['name']} | {p['price_eur']}€ | {p['timing']} | "
                    f"Composants: {', '.join([c['name'] + ' ' + c['dosage'] for c in p['components']])}"
                )
            catalog_txt = "\n".join(products_catalog_short)

            system_prompt = (
                "Tu es le Dr. Vance, micronutritionniste clinique chez AURA Nutraceutics.\n"
                "Tu analyses l'ensemble des réponses multi-critères du patient et ses notes personnelles pour formuler sa cure complète de 3 à 5 compléments issus EXCLUSIVEMENT du catalogue AURA ci-dessous.\n\n"
                f"CATALOGUE DES PRODUITS DISPONIBLES :\n{catalog_txt}\n\n"
                "Réponds OBLIGATOIREMENT en JSON valide avec cette structure :\n"
                "{\n"
                '  "formula_title": "Titre du protocole sur-mesure",\n'
                '  "archetype": "Profil identifié en 3-5 mots",\n'
                '  "diagnosis": "2 phrases d\'analyse clinique des causes sous-jacentes.",\n'
                '  "precision_impact": "1 à 2 phrases précises détaillant comment les précisions ou notes du patient ont orienté le choix.",\n'
                '  "product_ids": ["id1", "id2", "id3", "id4"],\n'
                '  "routine_advice": "Conseil d\'assimilation clair pour optimiser les horaires de prise."\n'
                "}"
            )

            user_content = f"Questionnaire patient (choix multiples autorisés) :\n{json.dumps(answers, ensure_ascii=False, indent=2)}\n\nNotes libres :\n\"{notes if notes else 'Aucune précision'}\""
            full_prompt = f"{system_prompt}\n\n{user_content}"
            raw_json = call_gemini(full_prompt, is_json=True, max_tokens=800)

            result_obj = None
            if raw_json:
                try:
                    result_obj = json.loads(raw_json)
                except Exception:
                    pass

            if not result_obj or 'product_ids' not in result_obj:
                final_res = generate_fallback_analysis(answers, notes)
            else:
                p_ids = result_obj.get('product_ids', [])
                matched_prods = find_products_by_ids(p_ids)
                if len(matched_prods) < 3:
                    final_res = generate_fallback_analysis(answers, notes)
                else:
                    actives = []
                    total_price = 0
                    for p in matched_prods:
                        total_price += p.get('price_eur', 0)
                        c0 = p.get('components', [{}])[0]
                        actives.append({
                            "id": p['id'],
                            "name": p['name'],
                            "dosage": c0.get('dosage', 'Dosage clinique'),
                            "timing": p.get('timing', 'Matin au repas'),
                            "reason": p.get('utilities', ['Soutien métabolique'])[0],
                            "price_eur": p.get('price_eur', 0)
                        })
                    final_res = {
                        "formula_title": result_obj.get('formula_title', 'Protocole Sur-Mesure AURA'),
                        "archetype": result_obj.get('archetype', 'Profil Personnalisé'),
                        "diagnosis": result_obj.get('diagnosis', ''),
                        "precision_impact": result_obj.get('precision_impact', 'Formule calibrée selon vos critères.'),
                        "actives": actives,
                        "total_price_eur": round(total_price, 2),
                        "pack_discount_price_eur": round(total_price * 0.82, 2),
                        "routine_advice": result_obj.get('routine_advice', 'Prenez vos gélules matin et soir avec un grand verre d\'eau.')
                    }

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(final_res, ensure_ascii=False).encode('utf-8'))
            return

        elif self.path == '/api/transcribe':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            try:
                data = json.loads(body)
            except Exception:
                self.send_response(400)
                self.end_headers()
                return

            audio_b64 = data.get('audio', '')
            mime_type = data.get('mime_type', 'audio/webm')

            if not isinstance(audio_b64, str) or not isinstance(mime_type, str):
                self.send_error(400, "Invalid audio payload")
                return
            try:
                raw_audio = base64.b64decode(audio_b64, validate=True)
            except (ValueError, binascii.Error):
                self.send_error(400, "Invalid audio encoding")
                return
            if not raw_audio or len(raw_audio) > 8 * 1024 * 1024:
                self.send_error(413, "Empty or oversized recording")
                return
            transcript = transcribe_audio(audio_b64, mime_type)
            if transcript is None:
                self.send_response(503)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Transcription indisponible. Réessayez dans un instant.'}).encode('utf-8'))
                return

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'text': transcript}, ensure_ascii=False).encode('utf-8'))
            return

        else:
            self.send_response(404)
            self.end_headers()

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == '__main__':
    with ThreadedHTTPServer(("", PORT), AuraRequestHandler) as httpd:
        print(f"Serveur AURA v2.0 démarré sur port {PORT} avec IA Gemini & Catalogue...")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nArrêt du serveur.")
            httpd.server_close()
