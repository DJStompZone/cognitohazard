# Local secrets

Run this from the project root:

```bash
python scripts/init_local_env.py
```

That creates:

- `local.env`
- `secrets/django_secret_key.txt`
- `secrets/postgres_password.txt`

The generated files are ignored by Git. Keep the `.example` files committed; do not commit real secret material. For production, use your platform secret manager, SOPS/age, Docker Swarm/Kubernetes secrets, or equivalent. Local Docker Compose secrets are useful hygiene, not magic encryption fairy dust.
