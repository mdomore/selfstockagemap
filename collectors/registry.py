from collections.abc import Callable

from .abribox import collect as collect_abribox
from .achacunsonbox import collect as collect_achacunsonbox
from .annexx import collect as collect_annexx
from .contientplus import collect as collect_contientplus
from .resotainer import collect as collect_resotainer
from .homebox import collect as collect_homebox
from .leaderbox import collect as collect_leaderbox
from .lebonbox import collect as collect_lebonbox
from .locabox import collect as collect_locabox
from .locakase import collect as collect_locakase
from .models import Centre
from .mondialbox import collect as collect_mondialbox
from .okbox import collect as collect_okbox
from .osm import collect as collect_osm
from .selfstock import collect as collect_selfstock
from .shurgard import collect as collect_shurgard
from .stocker_ranger import collect as collect_stocker_ranger
from .stockerseul import collect as collect_stockerseul
from .upep import collect as collect_upep
from .zebrabox import collect as collect_zebrabox

COLLECTORS: dict[str, Callable[[], list[Centre]]] = {
    "homebox": collect_homebox,
    "shurgard": collect_shurgard,
    "annexx": collect_annexx,
    "upep": collect_upep,
    "locakase": collect_locakase,
    "selfstock": collect_selfstock,
    "mondialbox": collect_mondialbox,
    "achacunsonbox": collect_achacunsonbox,
    "stockerseul": collect_stockerseul,
    "okbox": collect_okbox,
    "locabox": collect_locabox,
    "leaderbox": collect_leaderbox,
    "zebrabox": collect_zebrabox,
    "abribox": collect_abribox,
    "lebonbox": collect_lebonbox,
    "stocker_ranger": collect_stocker_ranger,
    "contientplus": collect_contientplus,
    "resotainer": collect_resotainer,
    "osm": collect_osm,
}
