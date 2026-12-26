"""
Resident profiles: create, edit, restore and retire.

Every field is one line of plain text: the prompts are line-based, so a newline typed into a
profile must not be able to add lines of its own.
"""
import re
import uuid

MAX_RESIDENTS = 10
LIMITS = {
    "name_en": 30, "name_zh": 30, "role_en": 40, "role_zh": 40,
    "persona_en": 300, "persona_zh": 300, "quirk_en": 160, "quirk_zh": 160,
}
OPTIONAL = ("quirk_en", "quirk_zh")
PROFILE_FIELDS = tuple(LIMITS) + ("color",)
# persona_edited bits: an edited persona replaces the built-in rotating facets for that language
EDITED_EN, EDITED_ZH = 1, 2
_RESERVED = ("gardener", "园丁")


def one_line(text: str) -> str:
    return " ".join((text or "").split())


def clean_profile(fields: dict) -> dict:
    """Validated copy of the given profile fields. Raises ValueError on anything unusable."""
    out = {}
    for key, value in fields.items():
        if key == "color":
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", value or ""):
                raise ValueError("color must be #rrggbb")
            out[key] = value
            continue
        if key not in LIMITS:
            raise ValueError(f"Unknown field: {key}")
        text = one_line(value)
        if not text and key not in OPTIONAL:
            raise ValueError(f"{key} must not be empty")
        if len(text) > LIMITS[key]:
            raise ValueError(f"{key} is too long (max {LIMITS[key]})")
        out[key] = text
    return out


class RosterMixin:
    def find_resident(self, res_id: str) -> dict:
        res = next((r for r in self.db.list_residents() if r["id"] == res_id), None)
        if res is None:
            raise KeyError(res_id)
        return res

    def _check_names(self, fields: dict, own_id: str = ""):
        """Names must be unique: whispers and commands find residents by name."""
        wanted = {fields[k].lower() for k in ("name_en", "name_zh") if k in fields}
        if wanted & set(_RESERVED):
            raise ValueError("That name is reserved")
        for r in self.db.list_residents():
            if r["id"] != own_id and wanted & {r["name_en"].lower(), r["name_zh"].lower()}:
                raise ValueError(f"Another resident is already called {r['name_en']} / {r['name_zh']}")

    def create_resident(self, name: str, persona: str, role: str = "", name_zh: str = "",
                        color: str = "#facc15", zone_id: str = "tea_pavilion", visitor_days: int = 0,
                        persona_zh: str = "", role_zh: str = "", quirk: str = "", quirk_zh: str = "") -> dict:
        from garden_engine import sim_clock
        with self._step_lock:
            if len(self.db.list_residents()) >= MAX_RESIDENTS:
                raise ValueError(f"Garden is full ({MAX_RESIDENTS} residents)")
            if zone_id not in {z["id"] for z in self.db.list_zones()}:
                raise ValueError("Unknown zone")
            name, persona = one_line(name), one_line(persona)
            if not name or not persona:
                raise ValueError("name and persona required")
            role = one_line(role) or ("Traveller" if visitor_days else "Newcomer")
            fields = clean_profile({
                "name_en": name, "name_zh": one_line(name_zh) or name,
                "role_en": role, "role_zh": one_line(role_zh) or role,
                "persona_en": persona, "persona_zh": one_line(persona_zh) or persona,
                "quirk_en": one_line(quirk) or "Still learning the garden's habits.",
                "quirk_zh": one_line(quirk_zh) or one_line(quirk) or "还在熟悉花园的规矩。",
                "color": color,
            })
            self._check_names(fields)
            rid = "guest_" + uuid.uuid4().hex[:6]
            self.db.upsert_resident({"id": rid, "zone_id": zone_id, **fields})
            tick = int(self.db.get_kv("tick", 0))
            day = sim_clock(tick)[0]
            leaves = day + min(14, visitor_days) if visitor_days > 0 else 0
            self.db.execute("UPDATE residents SET is_custom=1, leaves_day=? WHERE id=?", (leaves, rid))
            self.db.add_notice("Gardener", f"{fields['name_en']} has arrived in the garden.", sim_day=day, tick=tick)
            self.version += 1
            return self.find_resident(rid)

    def update_resident(self, res_id: str, changes: dict) -> dict:
        """Change any profile fields. Position, mood, memories and history are kept."""
        with self._step_lock:
            res = self.find_resident(res_id)
            fields = clean_profile(changes)
            fields = {k: v for k, v in fields.items() if v != res[k]}
            if not fields:
                return res
            self._check_names(fields, own_id=res_id)
            edited = res["persona_edited"]
            edited |= (EDITED_EN if "persona_en" in fields else 0) | (EDITED_ZH if "persona_zh" in fields else 0)
            if edited != res["persona_edited"]:
                # the current project came from the old character
                self.db.execute("DELETE FROM projects WHERE resident_id=?", (res_id,))
            self._write_profile(res_id, fields, edited)
            return self.find_resident(res_id)

    def reset_resident(self, res_id: str) -> dict:
        """Put an original resident back to the profile they were seeded with."""
        from garden_engine import RESIDENTS_SEED
        with self._step_lock:
            self.find_resident(res_id)
            seed = next((r for r in RESIDENTS_SEED if r["id"] == res_id), None)
            if seed is None:
                raise ValueError("Only the original residents have a profile to restore")
            fields = {k: seed[k] for k in PROFILE_FIELDS}
            self._check_names(fields, own_id=res_id)
            self.db.execute("DELETE FROM projects WHERE resident_id=?", (res_id,))
            self._write_profile(res_id, fields, 0)
            return self.find_resident(res_id)

    def _write_profile(self, res_id: str, fields: dict, edited: int):
        # column names come from PROFILE_FIELDS only (clean_profile rejects anything else)
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE residents SET {cols}, persona_edited=? WHERE id=?",
                        (*fields.values(), edited, res_id))
        self.version += 1

    def retire_resident(self, res_id: str, day: int = 0, tick: int = 0):
        """Soft-delete custom residents only; history is kept."""
        res = self.find_resident(res_id)
        if not res["is_custom"]:
            raise ValueError("The original residents cannot be removed")
        self.db.execute("UPDATE residents SET active=0 WHERE id=?", (res_id,))
        self.db.execute("UPDATE items SET holder_id='' WHERE holder_id=?", (res_id,))
        self.db.execute("UPDATE goals SET status='dropped' WHERE resident_id=? AND status='active'", (res_id,))
        self.version += 1
