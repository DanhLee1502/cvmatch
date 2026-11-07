"""④a Chuẩn hoá tên kỹ năng (vd: ReactJS, React.js → React)."""

# TODO: chuyển sang file taxonomy (JSON/DB) khi danh sách lớn dần
ALIASES: dict[str, str] = {
    "reactjs": "React",
    "react.js": "React",
    "nodejs": "Node.js",
    "node": "Node.js",
    "js": "JavaScript",
    "ts": "TypeScript",
    "postgres": "PostgreSQL",
    "k8s": "Kubernetes",
}


def normalize(skill: str) -> str:
    key = skill.strip().lower()
    return ALIASES.get(key, skill.strip())


def normalize_all(skills: list[str]) -> list[str]:
    return sorted({normalize(s) for s in skills if s.strip()})
