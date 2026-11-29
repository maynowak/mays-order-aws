"""MO-RC4-P02I-E2B: Cleanup-/Destroy-Vertrag (lokale Pruefungen).

Ein RC4-Teststack muss vollstaendig rueckbaubar sein, ohne fremde
Infrastruktur zu beruehren. Dieses Modul kapselt die *lokalen*, testbaren
Regeln des Vertrags:

- State-Cleanup darf ausschliesslich den State des eigenen Projekts adressieren
  (exakter Key ``env:/<project_name>/terraform.tfstate``).
- Gemeinsame Backend-Ressourcen (State-Bucket, Lock-Tabelle) und fremde
  Projekt-States sind geschuetzt.
- Ressourcen werden nie anhand eines Namenspraefixes geloescht; die einzige
  Quelle ist der Terraform-State des Projekts.

Es werden keine AWS-Operationen ausgefuehrt.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

# Ressourcen, die NIE durch einen RC4-Cleanup entfernt werden duerfen.
PROTECTED_RESOURCES: tuple[str, ...] = (
    "S3 mays-orders-tfstate-central-240571105849 (shared Terraform state bucket)",
    "DynamoDB mays-orders-terraform-locks (shared state lock table)",
    "RIS Terraform state (mays-ris-tf-state-dev / mays-ris-tf-lock)",
    "RIS-managed MO stack (ris-dev-mays-orders-*)",
    "CI roles mays-orders-development-ci-*",
    "CodePipeline mays-orders-development-ci-cd / directAWSGit-Mays-Order-AWS",
)

# State-Keys, die nie Ziel eines Cleanups sind (fremd oder geteilt).
PROTECTED_STATE_KEYS: tuple[str, ...] = (
    "terraform.tfstate",
    "env:/mays-orders/terraform.tfstate",
    "env:/mays-order-par/terraform.tfstate",
    "env:/mays-orders-privacy-test/terraform.tfstate",
)


def expected_state_key(project_name: str) -> str:
    """Der einzige zulaessige RC4-State-Key."""
    return f"env:/{project_name}/terraform.tfstate"


def validate_cleanup_target(
    state_key: str,
    project_name: str,
    *,
    protected_keys: Optional[Iterable[str]] = None,
) -> List[str]:
    """Prueft, ob ein State-Key als Cleanup-Ziel zulaessig ist."""
    errors: List[str] = []
    protected = set(protected_keys or PROTECTED_STATE_KEYS)

    if not project_name:
        errors.append("project_name fehlt: Cleanup-Ziel ist nicht bestimmbar.")
        return errors

    if state_key in protected:
        errors.append(
            f"State-Key '{state_key}' ist geschuetzt (geteilte oder fremde Infrastruktur)."
        )
        return errors

    expected = expected_state_key(project_name)
    if state_key != expected:
        errors.append(
            f"State-Key '{state_key}' ist nicht der State des Projekts "
            f"'{project_name}' (erwartet: '{expected}')."
        )

    return errors


def residual_resources(state_list_output: str) -> List[str]:
    """Liefert die im State verbliebenen Ressourcenadressen (ohne Leerzeilen)."""
    return [line.strip() for line in (state_list_output or "").splitlines() if line.strip()]


# Known shared/protected resource address/name fragments that must never be
# destroyed by an isolated project teardown.
PROTECTED_DESTROY_PATTERNS: tuple[str, ...] = (
    "mays-orders-tfstate-central-240571105849",
    "mays-orders-terraform-locks",
    "mays-ris-tf-state-dev",
    "mays-ris-tf-lock",
    "ris-dev-mays-orders",
    "mays-orders-development-ci-",
    "directawsgit-mays-order-aws",
)

# Identity keys extracted from plan/state before-values for ownership proof.
# No secret values are included.
_IDENTITY_KEYS = (
    "id",
    "arn",
    "name",
    "bucket",
    "function_name",
    "role",
    "policy_arn",
    "user_pool_id",
    "rest_api_id",
    "api_id",
    "stage_name",
    "log_group_name",
    "kms_key_id",
    "source_arn",
    "table_name",
)


def _normalize_actions(actions: object) -> List[str]:
    if not isinstance(actions, list) or not actions:
        return []
    return [str(a) for a in actions]


def _is_destroy_only(actions: List[str]) -> bool:
    # Terraform destroy plan uses ["delete"]; no-op/read are not destroy targets.
    return actions == ["delete"]


def _identity_payload(before: object) -> dict:
    """Extract non-secret identity fields. Empty dict means no evidence."""
    if not isinstance(before, dict):
        return {}
    identity: dict = {}
    for key in _IDENTITY_KEYS:
        value = before.get(key)
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            text = str(value).strip()
            if text:
                identity[key] = text
    if identity:
        return identity
    # Fallback: tags/tags_all only when they carry concrete non-empty values.
    for key in ("tags", "tags_all"):
        value = before.get(key)
        if isinstance(value, dict) and value:
            cleaned = {
                str(k).strip(): str(v).strip()
                for k, v in sorted(value.items())
                if str(k).strip() and str(v).strip()
            }
            if cleaned:
                identity[key] = cleaned
    return identity


def _resource_identity_fingerprint(before: object) -> str:
    """Stable, non-secret fingerprint from plan/state identity fields.

    Fail-closed: missing or empty identity evidence returns "missing" (never a
    valid hash), so callers cannot treat unknown identity as authorized.
    """
    import hashlib
    import json

    identity = _identity_payload(before)
    if not identity:
        return "missing"
    payload = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _actual_identity_values(before: object) -> List[str]:
    """Concrete identity strings for protected-resource checks."""
    identity = _identity_payload(before)
    values: List[str] = []
    for key, value in identity.items():
        if key in ("tags", "tags_all"):
            if isinstance(value, dict):
                values.extend([str(v) for v in value.values()])
            continue
        values.append(str(value))
    return values


def _inventory_index(managed_resource_inventory: object) -> dict:
    index = {}
    if not isinstance(managed_resource_inventory, list):
        return index
    for entry in managed_resource_inventory:
        if not isinstance(entry, dict):
            continue
        addr = str(entry.get("address") or "")
        if addr:
            index[addr] = entry
    return index


def _iter_prior_state_resources(plan: dict) -> List[dict]:
    """Walk prior_state managed resources (independent state evidence)."""
    if not isinstance(plan, dict):
        return []
    prior = plan.get("prior_state")
    if not isinstance(prior, dict):
        return []
    values = prior.get("values")
    if not isinstance(values, dict):
        return []
    root = values.get("root_module")
    if not isinstance(root, dict):
        return []
    out: List[dict] = []

    def walk(module: object) -> None:
        if not isinstance(module, dict):
            return
        resources = module.get("resources")
        if isinstance(resources, list):
            for r in resources:
                if isinstance(r, dict):
                    out.append(r)
        children = module.get("child_modules")
        if isinstance(children, list):
            for child in children:
                walk(child)

    walk(root)
    return out


def build_managed_resource_inventory(plan: dict) -> List[dict]:
    """Build deterministic managed-resource inventory from independent state evidence.

    MO-INSTALLER-LIFECYCLE-REMEDIATION-01C: inventory is derived from
    `prior_state` (state snapshot embedded in plan), not from proposed
    `resource_changes` delete targets. This prevents circular plan-to-manifest
    ownership proof. Data sources are excluded. No secret values are stored;
    identity is fingerprinted.
    """
    if not isinstance(plan, dict):
        return []
    inventory: List[dict] = []
    seen: set[str] = set()
    for res in _iter_prior_state_resources(plan):
        mode = str(res.get("mode") or "managed")
        if mode != "managed":
            continue
        addr = str(res.get("address") or "")
        if not addr or addr in seen:
            continue
        seen.add(addr)
        values = res.get("values") if isinstance(res.get("values"), dict) else {}
        inventory.append(
            {
                "address": addr,
                "type": str(res.get("type") or ""),
                "mode": "managed",
                "provider_name": str(res.get("provider_name") or ""),
                "identity_fingerprint": _resource_identity_fingerprint(values),
                "evidence_source": "prior_state",
            }
        )
    return sorted(inventory, key=lambda e: str(e.get("address") or ""))


def inspect_destroy_plan_resources(
    plan: dict,
    *,
    project_name: str,
    manifest: object = None,
    expected_account: Optional[str] = None,
    expected_region: Optional[str] = None,
    expected_workspace: Optional[str] = None,
    expected_state_key: Optional[str] = None,
    expected_backend: Optional[dict] = None,
) -> List[str]:
    """Fail-closed inspection of destroy plan resource changes.

    MO-INSTALLER-LIFECYCLE-REMEDIATION-01C: mandatory independent ownership
    proof. Planning permission never implies execution permission.
    - No circular plan-to-manifest ownership proof: inventory is derived from
      prior_state (independent state evidence), not proposed delete targets.
    - Actual resource identities are checked against prior_state and
      protected-patterns.
    - Empty/missing identity evidence fails closed.
    - Legitimate read-only data-source entries are distinguished from managed
      deletions.
    """
    errors: List[str] = []
    if not project_name:
        errors.append("project_name fehlt fuer Destroy-Ownership-Pruefung (fail-closed).")
    if not isinstance(plan, dict):
        return ["Destroy plan JSON ist kein Objekt (fail-closed)."]
    changes = plan.get("resource_changes")
    if not isinstance(changes, list) or not changes:
        return ["Destroy plan enthaelt keine resource_changes (fail-closed)."]

    # Independent state ownership evidence: prior_state managed resources.
    prior_resources = _iter_prior_state_resources(plan)
    prior_index: dict = {}
    for res in prior_resources:
        if not isinstance(res, dict):
            continue
        if str(res.get("mode") or "managed") != "managed":
            continue
        addr = str(res.get("address") or "")
        if not addr:
            continue
        prior_index[addr] = res
    if not prior_index:
        errors.append(
            "Unabhaengige State-Ownership-Evidenz fehlt oder ist leer (prior_state; fail-closed)."
        )

    inventory = _inventory_index(
        getattr(manifest, "managed_resource_inventory", None) if manifest is not None else None
    )
    manifest_has_inventory = isinstance(
        getattr(manifest, "managed_resource_inventory", None) if manifest is not None else None, list
    )

    if manifest is None:
        errors.append("Manifest fehlt: unabhaengiger Ownership-Nachweis unmoeglich (fail-closed).")
    elif not manifest_has_inventory:
        errors.append(
            "Manifest enthaelt keine managed_resource_inventory; Ownership-Nachweis unmoeglich (fail-closed)."
        )

    # Context binding checks (defense in depth) before resource loop.
    if manifest is not None:
        manifest_project = str(getattr(getattr(manifest, "deployment_id", None), "project", "") or "")
        if manifest_project and manifest_project != str(project_name):
            errors.append("Manifest-Projekt stimmt nicht mit erwartetem Projekt ueberein (fail-closed).")
        if expected_account and str(getattr(getattr(manifest, "deployment_id", None), "account_id", "")) != str(expected_account):
            errors.append("Manifest-Account stimmt nicht mit erwartetem Account ueberein (fail-closed).")
        if expected_region and str(getattr(manifest, "region", "")) != str(expected_region):
            errors.append("Manifest-Region stimmt nicht mit erwartetem Kontext ueberein (fail-closed).")
        if expected_workspace and str(getattr(manifest, "workspace", "")) != str(expected_workspace):
            errors.append("Manifest-Workspace stimmt nicht mit erwartetem Kontext ueberein (fail-closed).")
        if expected_state_key and str(getattr(manifest, "state_key", "")) != str(expected_state_key):
            errors.append("Manifest-State-Key stimmt nicht mit erwartetem State-Key ueberein (fail-closed).")
        if expected_backend is not None:
            manifest_backend = getattr(manifest, "backend", None)
            if manifest_backend != expected_backend:
                errors.append("Manifest-Backend stimmt nicht mit erwartetem Backend ueberein (fail-closed).")
        lineage = getattr(manifest, "state_lineage", None)
        serial = getattr(manifest, "state_serial", None)
        if lineage in (None, "") or serial is None:
            errors.append("Manifest-State-Lineage/Serial fehlt (Ownership-Nachweis unvollstaendig, fail-closed).")
        prior_state = plan.get("prior_state") if isinstance(plan.get("prior_state"), dict) else None
        if prior_state is not None:
            ps_lineage = prior_state.get("lineage")
            ps_serial = prior_state.get("serial")
            if ps_lineage and lineage and str(ps_lineage) != str(lineage):
                errors.append("Plan-prior_state-Lineage stimmt nicht mit Manifest-Lineage ueberein (fail-closed).")
            if ps_serial is not None and serial is not None and int(ps_serial) != int(serial):
                errors.append("Plan-prior_state-Serial stimmt nicht mit Manifest-Serial ueberein (fail-closed).")

    seen_addresses: set[str] = set()
    managed_destroy_addresses: set[str] = set()
    for change in changes:
        if not isinstance(change, dict):
            errors.append("Ungueltiger resource_change-Eintrag (fail-closed).")
            continue
        address = str(change.get("address") or "<unknown>")
        rtype = str(change.get("type") or "")
        mode = str(change.get("mode") or "managed")
        provider_name = str(change.get("provider_name") or "")
        actions = _normalize_actions((change.get("change") or {}).get("actions"))
        before = (change.get("change") or {}).get("before")

        if not actions:
            errors.append(f"Aktionen fuer '{address}' fehlen (fail-closed).")
            continue
        if address in seen_addresses:
            errors.append(f"Doppelte Ressourcenadresse im Destroy-Plan: '{address}'.")
            continue
        seen_addresses.add(address)

        # Legitimate read-only data-source entries are not managed deletions.
        if mode == "data":
            if "delete" in actions:
                errors.append(f"Data source mit Delete-Aktion nicht erlaubt: '{address}'.")
                continue
            if any(a not in ("no-op", "read") for a in actions):
                errors.append(
                    f"Ungueltige Data-Source-Aktion {actions} bei '{address}' (fail-closed)."
                )
            # read/no-op data sources are allowed and ignored for destroy ownership.
            continue

        if mode != "managed":
            errors.append(f"Unbekannter Ressourcenmodus '{mode}' bei '{address}' (fail-closed).")
            continue
        if not _is_destroy_only(actions):
            errors.append(
                f"Nicht-destruktive oder ungueltige Aktion {actions} bei '{address}' - kein reiner Destroy-Plan."
            )
            continue

        managed_destroy_addresses.add(address)

        # Actual identity values must be checked for protected/shared resources.
        haystack_parts = [address, rtype, provider_name, *(_actual_identity_values(before))]
        haystack = " ".join(str(p) for p in haystack_parts).lower()
        for pattern in PROTECTED_DESTROY_PATTERNS:
            if pattern.lower() in haystack:
                errors.append(
                    f"Geschuetzte/gemeinsame Ressource im Destroy-Plan: '{address}' matched '{pattern}'."
                )

        actual_fp = _resource_identity_fingerprint(before)
        if actual_fp == "missing":
            errors.append(
                f"Identitaetsevidenz fehlt oder ist leer fuer '{address}' (fail-closed)."
            )

        # Independent prior_state ownership proof.
        prior_res = prior_index.get(address)
        if prior_res is None:
            errors.append(
                f"Ressource '{address}' fehlt in unabhaengiger prior_state-Ownership-Evidenz (fail-closed)."
            )
        else:
            if str(prior_res.get("type") or "") != rtype:
                errors.append(
                    f"Ressourcentyp-Mismatch fuer '{address}' zwischen Plan und prior_state (fail-closed)."
                )
            prior_fp = _resource_identity_fingerprint(prior_res.get("values") if isinstance(prior_res.get("values"), dict) else {})
            if prior_fp == "missing":
                errors.append(
                    f"prior_state-Identitaetsevidenz fehlt oder ist leer fuer '{address}' (fail-closed)."
                )
            elif actual_fp != "missing" and prior_fp != actual_fp:
                errors.append(
                    f"Identitaetsfingerabdruck-Mismatch fuer '{address}' zwischen Plan und prior_state (fail-closed)."
                )

        # Manifest-bound inventory proof (must be consistent with independent state evidence).
        if manifest is not None and manifest_has_inventory:
            entry = inventory.get(address)
            if entry is None:
                errors.append(
                    f"Ressource '{address}' ist nicht in der manifestgebundenen Managed-Inventory (fail-closed)."
                )
                continue
            if str(entry.get("type") or "") != rtype:
                errors.append(
                    f"Ressourcentyp-Mismatch fuer '{address}': Plan {rtype!r}, Inventory {entry.get('type')!r}."
                )
            if str(entry.get("mode") or "managed") != "managed":
                errors.append(f"Inventory-Eintrag fuer '{address}' ist nicht managed (fail-closed).")
            expected_fp = str(entry.get("identity_fingerprint") or "")
            if not expected_fp or expected_fp == "missing":
                errors.append(f"Inventory-Identitaetsfingerabdruck fehlt oder ist leer fuer '{address}' (fail-closed).")
            elif actual_fp != "missing" and expected_fp != actual_fp:
                errors.append(
                    f"Identitaetsfingerabdruck-Mismatch fuer '{address}' (Ownership/State-Bindung verletzt)."
                )
            if prior_res is not None:
                prior_fp = _resource_identity_fingerprint(prior_res.get("values") if isinstance(prior_res.get("values"), dict) else {})
                if prior_fp != "missing" and expected_fp not in ("", "missing") and prior_fp != expected_fp:
                    errors.append(
                        f"Manifest-Inventory stimmt nicht mit prior_state fuer '{address}' ueberein (fail-closed)."
                    )

    # Reconcile inventory completeness: all managed deletions must be accounted for
    # and inventory must not claim unknown extra entries outside prior_state.
    if manifest is not None and manifest_has_inventory:
        inv_addresses = {str(e.get("address") or "") for e in inventory.values() if str(e.get("address") or "")}
        planned = set(managed_destroy_addresses)
        missing_from_plan = sorted(a for a in inv_addresses - planned if a)
        if missing_from_plan:
            errors.append(
                "Manifest-Inventory nicht vollstaendig im Destroy-Plan abgebildet: "
                + ", ".join(missing_from_plan[:20])
            )
        extra_in_inventory = sorted(a for a in inv_addresses - set(prior_index.keys()) if a)
        if extra_in_inventory:
            errors.append(
                "Manifest-Inventory enthaelt Eintraege ohne prior_state-Ownership-Evidenz: "
                + ", ".join(extra_in_inventory[:20])
            )

    return errors

