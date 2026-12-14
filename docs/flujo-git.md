# Flujo de trabajo en equipo (2 integrantes)

```
main     ●────────────●──────────────────●   (tags v1.0.0, v1.1.0)
          \          /                  /
develop    ●──●──●──●──────●──●────────●
            \    /        \   /
feature/*    ●──●          ●─●
```
- `main`: siempre desplegable. Solo recibe merges desde `develop` mediante Pull/Merge Request.
- `develop`: integración. Cada `feature/*` entra por Pull Request con revisión del otro integrante.
- Convención de commits: `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`.
- Versionado semántico: `git tag -a v1.0.0 -m "Primera versión estable"`.
