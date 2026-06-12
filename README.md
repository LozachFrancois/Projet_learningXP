# 🚆 TrainWise — Projet Learning XP

Application web de recherche d’itinéraires ferroviaires basée sur l’API SNCF Open Data, enrichie par des indicateurs environnementaux ADEME et déployée dans une architecture Docker sécurisée avec reverse proxy Nginx.

---

# 📖 Présentation

TrainWise permet aux utilisateurs de :

* Rechercher des trajets ferroviaires partout en France
* Consulter les correspondances détaillées
* Visualiser les perturbations SNCF en temps réel
* Estimer l'empreinte carbone d'un trajet
* Identifier les services d'accessibilité disponibles
* Accéder à une interface moderne inspirée de SNCF Connect

Le projet a été conçu dans une logique DevSecOps avec une sécurisation à plusieurs niveaux :

* Application Flask
* Conteneur Docker
* Reverse Proxy Nginx
* Infrastructure HTTPS

---

# 🧱 Architecture globale

```text
                    INTERNET
                        │
                        ▼
                HTTPS (443)
                        │
                        ▼
            NGINX Reverse Proxy
                        │
                        ▼
          Gunicorn + Flask (Docker)
                        │
         ┌──────────────┴──────────────┐
         ▼                             ▼
    API SNCF Open Data         API ADEME CO₂
```

---

# ⚙️ Stack Technique

## Backend

* Python 3.12
* Flask
* Gunicorn
* Requests
* Flask-Limiter

## Infrastructure

* Docker
* Docker Compose
* Nginx Stable Alpine

## APIs

* SNCF Open Data
* ADEME Impact CO₂

---

# 🌐 Fonctionnalités

## 🚄 Recherche d’itinéraires

* Recherche SNCF en temps réel
* Départ ou arrivée à heure donnée
* Gestion des correspondances
* Affichage détaillé des sections du trajet
* Autocomplétion des gares

---

## 🌱 Score environnemental

Calcul de l’impact carbone :

* Priorité aux données ADEME
* Fallback SNCF CO₂
* Distance calculée via formule de Haversine
* Affichage de la source utilisée

---

## ♿ Accessibilité PMR

Filtre dédié aux personnes à mobilité réduite :

Affichage des services disponibles :

* ♿ Gare accessible
* 🛗 Ascenseur
* 🚻 Toilettes PMR
* 👨‍🦽 Assistance disponible

---

## 🚨 Perturbations SNCF

Page dédiée :

* Retards importants
* Suppressions de trains
* Informations voyageurs
* Actualisation dynamique

---

## 📊 API Interne

### Recherche trajets

```http
GET /api/journeys
```

### Perturbations

```http
GET /api/disruptions
```

### Autocomplétion

```http
GET /autocomplete
```

---

# 🔐 Sécurité Implémentée

TrainWise applique une stratégie de défense en profondeur.

---

# 🧱 Sécurité Applicative (Flask)

## Headers HTTP

Ajout automatique de :

```http
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
X-XSS-Protection: 1; mode=block
Referrer-Policy: no-referrer
Permissions-Policy
Strict-Transport-Security
```

---

## Validation des requêtes

Autorisation uniquement des méthodes :

```text
GET
POST
```

Toutes les autres méthodes :

```http
405 Method Not Allowed
```

---

## Protection Rate Limiting

Utilisation de :

```python
Flask-Limiter
```

Protection contre :

* bruteforce
* scraping abusif
* flood de requêtes

---

## Validation utilisateur

Protection contre :

* champs de gares vides
* dates invalides
* dates passées
* erreurs SNCF mal formatées

Messages utilisateur explicites via pop-up.

---

# 🐳 Sécurité Docker

Le conteneur applicatif est fortement durci.

---

## Utilisateur non-root

```dockerfile
USER appuser
```

Aucun processus ne tourne en root.

---

## Système de fichiers en lecture seule

```yaml
read_only: true
```

Empêche toute modification du conteneur.

---

## Suppression des capacités Linux

```yaml
cap_drop:
  - ALL
```

Réduction maximale de la surface d’attaque.

---

## Interdiction d'élévation de privilèges

```yaml
security_opt:
  - no-new-privileges:true
```

Protection contre certaines escalades de privilèges.

---

## Stockage temporaire en mémoire

```yaml
tmpfs:
  - /tmp
  - /var/tmp
```

Aucune persistance des fichiers temporaires.

---

## Limitation ressources

```yaml
mem_limit: 512m
cpus: "1.0"
```

Protection contre :

* DoS mémoire
* surcharge CPU

---

## Healthcheck Docker

Vérification automatique :

```yaml
healthcheck:
```

Le service est considéré sain uniquement si Flask répond correctement.

---

# 🌐 Sécurité Nginx

---

## Reverse Proxy HTTPS

Redirection forcée :

```text
HTTP → HTTPS
```

---

## TLS Moderne

Protocoles autorisés :

```text
TLS 1.2
TLS 1.3
```

---

## HSTS

```http
Strict-Transport-Security
```

Force l'utilisation du HTTPS.

---

## Content Security Policy (CSP)

Protection contre :

* XSS
* chargement de scripts externes malveillants
* clickjacking

Politique :

```text
default-src 'self'
frame-ancestors 'none'
form-action 'self'
```

---

## Rate Limiting Nginx

```nginx
5 requêtes / seconde
burst = 10
```

Protection contre :

* bots
* scans automatisés
* mini attaques DDoS

---

## Masquage de version

```nginx
server_tokens off;
```

Empêche la divulgation de la version Nginx.

---

## Protection des fichiers sensibles

Blocage de :

```text
.env
.git
.htaccess
.svn
.log
.ini
.conf
```

---

## Timeouts sécurisés

Réduction des :

```nginx
client_body_timeout
client_header_timeout
send_timeout
```

Protection Slowloris.

---

# 🌍 Domaine de test

Ajout dans :

```text
/etc/hosts
```

```text
127.0.0.1 trainwise.fr
127.0.0.1 www.trainwise.fr
```

Accès :

```text
https://www.trainwise.fr
```

---

# 🧠 Variables d’environnement

Créer un fichier :

```env
SNCF_API_KEY=xxxxxxxxxxxx
ADEME_API_KEY=xxxxxxxxxxxx
```

---

# 🐳 Déploiement

## Build

```bash
docker compose build
```

---

## Démarrage

```bash
docker compose up -d
```

---

## Vérifier les logs

```bash
docker compose logs -f
```

---

## Arrêt

```bash
docker compose down
```

---

## Reconstruction complète

```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

---

# 🔐 Génération du certificat HTTPS

```bash
mkdir certs

openssl req -x509 -nodes -days 365 \
-newkey rsa:2048 \
-keyout certs/trainwise.key \
-out certs/trainwise.crt
```

---

# 📂 Structure du projet

```text
Projet_learningXP/
│
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── nginx.conf
├── .env
├── .dockerignore
├── LICENSE
│
├── certs/
│   ├── trainwise.crt
│   └── trainwise.key
│
├── templates/
│   ├── index.html
│   ├── results.html
│   └── disruptions.html
│
├── static/
│   ├── trainwise_logo_dark.png
│   ├── trainwise_logo_light.png
│   └── favicon.png
│   
│
└── README.md
```

---

# 🔧 Commandes utiles

## Docker

```bash
docker ps
docker images
docker logs trainwise
docker exec -it trainwise sh
```

---

## Docker Compose

```bash
docker compose up -d
docker compose down
docker compose restart
docker compose logs -f
```

---

## Vérification sécurité

Inspecter les headers :

```bash
curl -I https://www.trainwise.fr
```

Tester TLS :

```bash
openssl s_client -connect trainwise.fr:443
```

---

# 🚀 Améliorations futures

* Authentification JWT
* Monitoring Prometheus
* Dashboard Grafana
* Fail2Ban
* WAF ModSecurity + OWASP CRS
* CI/CD GitHub Actions
* Analyse Trivy
* SAST / Dependency Check
* Déploiement Kubernetes

---

# 🏁 Conclusion

TrainWise démontre la mise en œuvre d'une application web moderne intégrant :

* APIs réelles SNCF et ADEME
* Développement Python Flask
* Conteneurisation Docker
* Reverse Proxy Nginx
* HTTPS
* Sécurisation multi-couches
* Architecture proche des standards de production

Le projet combine ainsi développement logiciel, administration système, cybersécurité et déploiement cloud-native dans un environnement cohérent et reproductible.
