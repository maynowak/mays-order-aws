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


def _resource_identity_fingerprint(before: object) -> str:
    """Stable, non-secret fingerprint from plan/state identity fields."""
    import hashlib
    import json

    if not isinstance(before, dict):
        return "missing"
    identity = {}
    for key in _IDENTITY_KEYS:
        value = before.get(key)
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            identity[key] = str(value)
    if not identity:
        # Fallback: stable keys that are not obviously secret-bearing blobs.
        for key in ("tags", "tags_all"):
            value = before.get(key)
            if isinstance(value, dict):
                identity[key] = {str(k): str(v) for k, v in sorted(value.items())}
    payload = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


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


def build_managed_resource_inventory(plan: dict) -> List[dict]:
    """Build deterministic managed-resource inventory from plan JSON.

    Captures delete-target identity evidence from `change.before`. Data sources
    are excluded. No secret values are stored; identity is fingerprinted.
    """
    if not isinstance(plan, dict):
        return []
    changes = plan.get("resource_changes")
    if not isinstance(changes, list):
        return []
    inventory: List[dict] = []
    for change in changes:
        if not isinstance(change, dict):
            continue
        mode = str(change.get("mode") or "managed")
        if mode != "managed":
            continue
        actions = _normalize_actions((change.get("change") or {}).get("actions"))
        if "delete" not in actions:
            continue
        before = (change.get("change") or {}).get("before")
        inventory.append(
            {
                "address": str(change.get("address") or ""),
                "type": str(change.get("type") or ""),
                "mode": "managed",
                "provider_name": str(change.get("provider_name") or ""),
                "action": actions,
                "identity_fingerprint": _resource_identity_fingerprint(before),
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

    Planning permission never implies execution permission. This check enforces
    mandatory destroy-time controls: delete-only actions, no known
    shared/protected targets, positive ownership proof against manifest-bound
    managed inventory when provided, and data-source/action sanity.
    """
    errors: List[str] = []
    if not project_name:
        errors.append("project_name fehlt fuer Destroy-Ownership-Pruefung (fail-closed).")
    if not isinstance(plan, dict):
        return ["Destroy plan JSON ist kein Objekt (fail-closed)."]
    changes = plan.get("resource_changes")
    if not isinstance(changes, list) or not changes:
        return ["Destroy plan enthaelt keine resource_changes (fail-closed)."]

    inventory = _inventory_index(
        getattr(manifest, "managed_resource_inventory", None) if manifest is not None else None
    )
    manifest_has_inventory = isinstance(
        getattr(manifest, "managed_resource_inventory", None) if manifest is not None else None, list
    )

    seen_addresses: set[str] = set()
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
        if not _is_destroy_only(actions):
            errors.append(
                f"Nicht-destruktive oder ungueltige Aktion {actions} bei '{address}' - kein reiner Destroy-Plan."
            )
            continue
        if mode == "data":
            errors.append(f"Data source im Destroy-Plan nicht erlaubt: '{address}'.")
            continue
        if mode != "managed":
            errors.append(f"Unbekannter Ressourcenmodus '{mode}' bei '{address}' (fail-closed).")
            continue
        if address in seen_addresses:
            errors.append(f"Doppelte Ressourcenadresse im Destroy-Plan: '{address}'.")
            continue
        seen_addresses.add(address)

        haystack = f"{address} {rtype} {provider_name}".lower()
        for pattern in PROTECTED_DESTROY_PATTERNS:
            if pattern.lower() in haystack:
                errors.append(
                    f"Geschuetzte/gemeinsame Ressource im Destroy-Plan: '{address}' matched '{pattern}'."
                )

        # Positive ownership proof against manifest-bound inventory.
        if manifest is not None:
            if not manifest_has_inventory:
                errors.append(
                    "Manifest enthaelt keine managed_resource_inventory; Ownership-Nachweis unmoeglich (fail-closed)."
                )
                break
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
            actual_fp = _resource_identity_fingerprint(before)
            if not expected_fp:
                errors.append(f"Inventory-Identitaetsfingerabdruck fehlt fuer '{address}' (fail-closed).")
            elif expected_fp != actual_fp:
                errors.append(
                    f"Identitaetsfingerabdruck-Mismatch fuer '{address}' (Ownership/State-Bindung verletzt)."
                )

    # Reconcile inventory completeness: manifest inventory resources must be accounted for.
    if manifest is not None and manifest_has_inventory:
        inv_addresses = {str(e.get("address") or "") for e in inventory.values()}
        planned = set(seen_addresses)
        missing_from_plan = sorted(a for a in inv_addresses - planned if a)
        if missing_from_plan:
            errors.append(
                "Manifest-Inventory nicht vollstaendig im Destroy-Plan abgebildet: "
                + ", ".join(missing_from_plan[:20])
            )

    # Context binding checks (defense in depth).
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

    return errors
