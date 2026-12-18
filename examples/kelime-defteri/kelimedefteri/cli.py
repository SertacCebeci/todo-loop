"""Command line interface: argument parsing and command dispatch."""

import argparse
import sys

PROG = "kelime"

# One line per command, shown in `kelime --help`.
COMMANDS = [
    ("ekle", "Deftere yeni bir kelime ve anlamını ekler."),
    ("liste", "Kelimeleri alfabe sırasıyla listeler."),
    ("sil", "Bir kelimeyi defterden siler."),
    ("quiz", "Kelimelerin anlamını sorarak seni sınar."),
    ("disa-aktar", "Defteri paylaşılabilir bir HTML sayfasına döker."),
]

# Command name -> function(args) -> exit code. Items add their command here.
HANDLERS = {}


class TurkishHelpFormatter(argparse.RawDescriptionHelpFormatter):
    """argparse help with a Turkish usage prefix and one line per command."""

    def _iter_indented_subactions(self, action):
        # List commands at the same indent as options, so names fit the column.
        try:
            get_subactions = action._get_subactions
        except AttributeError:
            return
        yield from get_subactions()

    def _format_action(self, action):
        text = super()._format_action(action)
        if action.nargs == argparse.PARSER:
            # Drop the "<komut>" header line above the command list.
            text = text.split("\n", 1)[1]
        return text

    def add_usage(self, usage, actions, groups, prefix=None):
        if prefix is None:
            prefix = "Kullanım: "
        return super().add_usage(usage, actions, groups, prefix)


def _new_parser(**kwargs):
    parser = argparse.ArgumentParser(
        formatter_class=TurkishHelpFormatter, add_help=False, **kwargs)
    parser._positionals.title = "argümanlar"
    parser._optionals.title = "seçenekler"
    parser.add_argument("-h", "--help", action="help",
                        help="bu yardım mesajını gösterir ve çıkar")
    return parser


def build_parser():
    parser = _new_parser(
        prog=PROG,
        description="Türkçe kelime defteri: öğrendiğin kelimeleri kaydet, "
                    "listele, kendini sına ve HTML olarak paylaş.",
        epilog=(
            "Defter dosyası: varsayılan olarak ~/.kelime-defteri.json.\n"
            "Başka bir dosya kullanmak için KELIME_DOSYA ortam değişkenine "
            "onun yolunu ver.\n\n"
            f"Bir komutun ayrıntıları için: {PROG} <komut> --help"
        ),
    )
    sub = parser.add_subparsers(dest="komut", title="komutlar", metavar="<komut>")
    for name, summary in COMMANDS:
        sub.add_parser(name, help=summary, description=summary,
                       formatter_class=TurkishHelpFormatter, add_help=False)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.komut is None:
        parser.print_help(sys.stderr)
        return 2
    handler = HANDLERS.get(args.komut)
    if handler is None:
        print(f"{args.komut}: bu komut henüz hazır değil.", file=sys.stderr)
        return 1
    return handler(args)
