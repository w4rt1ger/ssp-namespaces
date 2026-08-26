# Kubernetes
kubectl apply -f deployment.yaml

kubectl apply -f kind-config.yaml

kubectl apply -f rbac.yaml

kubectl delete pod -l app=ns-webapp

kubectl get pods -w

kubectl logs -l app=ns-webapp --tail=80

# App
## Build docker-image
in Ordner ns-webapp
`docker build -t ns-webapp:local .`
## Upload into docker-image
`kind load docker-image ns-webapp:local --name ssp-cluster`

# Okta
"firma": https://integrator-4621105.okta.com/
roman.staerk@demirtag.de
Passwort ist in Google passwords von roman

Okta-Login lässt sich mit OIDC (OpenID Connect) und der Python-Bibliothek Authlib einbauen. 
Okta-App registrieren, 
Flask-App mit Login/Logout/Callback erweitern, 
Secrets sauber in Kubernetes ablegen.

1. Okta-App registrieren
   Falls noch nicht vorhanden: kostenlosen Account auf developer.okta.com anlegen.

Okta Admin Console → Applications → Create App Integration
Sign-in method: OIDC – OpenID Connect
Application type: Web Application
Sign-in redirect URIs: http://localhost:8080/authorize
Sign-out redirect URIs: http://localhost:8080/
Speichern → du bekommst Client ID, Client Secret und deine Okta Domain (z. B. dev-12345678.okta.com)
Notiere dir:

bash
OKTA_CLIENT_ID=xxxxx
OKTA_CLIENT_SECRET=xxxxx
OKTA_ISSUER=https://dev-12345678.okta.com/oauth2/default
2. Secrets in Kubernetes anlegen
   Statt Klartext im Deployment, als K8s-Secret:

bash
kubectl create secret generic okta-secret \-t
--from-literal=OKTA_CLIENT_ID=xxxxx \
--from-literal=OKTA_CLIENT_SECRET=xxxxx \
--from-literal=OKTA_ISSUER=https://dev-12345678.okta.com/oauth2/default \
--from-literal=FLASK_SECRET_KEY=$(openssl rand -hex 32)
Prüfen:

bash
kubectl get secret okta-secret