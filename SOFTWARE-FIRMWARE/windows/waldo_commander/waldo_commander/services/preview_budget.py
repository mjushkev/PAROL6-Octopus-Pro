"""Bound visualization collection while the user program executes."""


class PreviewLimit(BaseException):
    """Stop the worker's program even if it catches ordinary motion errors."""


class PreviewBudget:
    def __init__(self, max_segments: int):
        self.limit = max(1, max_segments)
        self.remaining = self.limit * 4
        self.motion_remaining = self.limit
        self.points_remaining = 200_000

    def consume_motion(self):
        if self.motion_remaining <= 0:
            raise PreviewLimit(f"Preview stopped at its {self.limit}-command limit.")
        self.motion_remaining -= 1

    def collector(self):
        budget = self

        class BoundedList(list):
            def append(self, item):
                if len(self) >= budget.limit or budget.remaining <= 0:
                    raise PreviewLimit(f"Preview stopped at its {budget.limit}-item limit.")
                points = sum(len(item.get(key) or []) for key in ("points", "joint_trajectory")) if isinstance(item, dict) else len(getattr(item, "tcp_path", None) or [])
                if points > budget.points_remaining:
                    raise PreviewLimit("Preview stopped at its 200,000-point limit.")
                budget.points_remaining -= points
                budget.remaining -= 1
                super().append(item)

            def consume_motion(self):
                budget.consume_motion()

            def extend(self, items):
                for item in items:
                    self.append(item)

        return BoundedList()
