"""The desktop window (plain tkinter + ttk)."""


def run(start_hidden: bool = False) -> None:
    from .window import App
    App(start_hidden=start_hidden).run()
