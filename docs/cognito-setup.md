# Cognito Setup (for ALB Authentication)

1. Create **User Pool** (e.g., `aiint-dev`).
2. Create **App Client** (no secret) and enable `openid` scope.
3. Configure **Hosted UI Domain** (e.g., `aiint-dev-auth`).
4. Create/validate an **ACM certificate** for `api.dev.example.com` in **us-east-1**.
5. Replace the following in `infra/k8s/dev/ingress.yaml`:
   - `alb.ingress.kubernetes.io/certificate-arn`
   - `UserPoolArn`, `UserPoolClientId`, `UserPoolDomain` in `alb.ingress.kubernetes.io/auth-idp-cognito`
6. Point DNS (Route 53) `api.dev.example.com` → ALB after Ingress provisions.

This offloads auth at the ALB; services receive authenticated traffic only.
