"""Create the data/ folder tree and report files the DB references but are missing."""
from data_layout import DataLayout
from repository import GameRepository


class DataAudit:
    def __init__(self, layout: DataLayout, repo: GameRepository):
        self.layout = layout
        self.repo = repo

    def make_folders(self):
        """Create data/ tree: fixed folders plus the sub-folders the DB references."""
        layout = self.layout
        for d in layout.all_dirs:
            d.mkdir(parents=True, exist_ok=True)
        layout.ensure_hatari_config()
        for _ga_id, kind, value in self.repo.referenced_paths():
            p = layout.resolver_for(kind)(value)
            # Skip deep HardDisk trees; they are created on demand.
            if p and len(p.relative_to(layout.data).parts) <= 4:
                p.parent.mkdir(parents=True, exist_ok=True)

    def needs_populating(self):
        """Create the folder tree; True if the database or the game files are missing. Raises OSError."""
        self.make_folders()
        return (not self.layout.db_path.is_file()
                or not any(p.is_file() for p in self.layout.games.rglob("*")))

    def missing(self, limit=None):
        """Yield (GA_Id, kind, path) for referenced files not present on disk."""
        n = 0
        for ga_id, kind, value in self.repo.referenced_paths():
            p = self.layout.resolver_for(kind)(value)
            if p and not p.exists():
                yield ga_id, kind, p
                n += 1
                if limit and n >= limit:
                    return


if __name__ == "__main__":
    _layout = DataLayout()
    _repo = GameRepository(_layout.db_path)
    try:
        DataAudit(_layout, _repo).make_folders()
    finally:
        _repo.close()
    print(f"Folders created under {_layout.data}")
