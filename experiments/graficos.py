"""Genera las figuras a partir de las medianas guardadas."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from experiments.benchmark import OUT


def generar():
    df = pd.read_csv(OUT / "resumen.csv")
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "text.color": "#000000",
            "axes.titleweight": "bold",
            "axes.titlecolor": "#000000",
            "axes.prop_cycle": plt.cycler(
                color=["#7353b0", "#337fbb", "#008475", "#d37526"]
            ),
        }
    )
    corte = df[(df.original_B == 131072) | (df.caso == "PDF del curso")]
    for nombre, campos, titulo, nota in [
        (
            "ahorro",
            [("ahorro_pct", "Ahorro respecto al original (%)", 1)],
            "Reducción del tamaño por tipo de entrada",
            "Valores negativos indican expansión. Se comparan flujos sin el contenedor .clab.",
        ),
        (
            "tiempos",
            [("comp_ms", "Compresión (ms)", 1), ("rec_ms", "Recuperación (ms)", 1)],
            "Tiempo de procesamiento",
            "Mediana de cinco ejecuciones. Escala logarítmica, sin operaciones de disco.",
        ),
        (
            "memoria",
            [
                ("pico_comp_B", "Compresión (KiB)", 1024),
                ("pico_rec_B", "Recuperación (KiB)", 1024),
            ],
            "Pico de memoria rastreada por bloque",
            "Una pasada con tracemalloc. Escala logarítmica. No equivale a la memoria total del proceso.",
        ),
    ]:
        fig, axes = plt.subplots(
            len(campos), 1, figsize=(11, 3.5 * len(campos) + 1.6), squeeze=False
        )
        for ax, (campo, tit, factor) in zip(axes[:, 0], campos):
            tabla = (
                corte.pivot(index="caso", columns="metodo", values=campo).reindex(
                    index=corte.caso.unique(), columns=df.metodo.unique()
                )
                / factor
            )
            tabla.plot.bar(
                ax=ax, rot=0, width=0.8, legend=False, logy=nombre != "ahorro"
            )
            ax.set_xlabel("")
            ax.set_axisbelow(True)
            ax.grid(axis="y", color="#dde6ec")
            ax.set_title(tit, loc="left", fontsize=11)
            if nombre == "ahorro":
                ax.axhline(0, color="#000000", lw=0.8)
                ax.set_ylim(min(-22, tabla.min().min() - 13), 118)
                for bars in ax.containers:
                    ax.bar_label(
                        bars,
                        fmt=lambda x: "≈0" if abs(x) < 0.05 else f"{x:.1f}",
                        fontsize=8,
                        padding=2,
                    )
        fig.suptitle(titulo, x=0.08, ha="left", fontsize=17, fontweight="bold", y=0.97)
        fig.legend(
            *axes[0, 0].get_legend_handles_labels(),
            loc="upper left",
            bbox_to_anchor=(0.07, 1 - 0.43 / fig.get_figheight()),
            ncol=4,
            frameon=False,
        )
        fig.subplots_adjust(
            left=0.08,
            right=0.98,
            bottom=0.78 / fig.get_figheight(),
            top=1 - 1.18 / fig.get_figheight(),
            hspace=0.42,
        )
        fig.text(
            0.08,
            0.04,
            "Entradas sintéticas de 128 KiB y PDF completo cuando está disponible. "
            + nota,
            fontsize=8,
        )
        fig.savefig(OUT / (nombre + ".png"), dpi=150)
        plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    for ax, (caso, grupo) in zip(
        axes.flat, df[df.caso != "PDF del curso"].groupby("caso")
    ):
        for metodo, g in grupo.groupby("metodo", sort=False):
            ax.plot(g.original_B / 1024, g.comp_ms, "o-", label=metodo)
        ax.set_title(caso, loc="left")
        ax.set_yscale("log")
        ax.set_xticks([1, 16, 64, 128])
        ax.grid(color="#dde6ec")
    fig.suptitle(
        "Tiempo de compresión según el tamaño de entrada",
        fontsize=16,
        fontweight="bold",
    )
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="upper center",
        bbox_to_anchor=(0.5, 0.935),
        ncol=4,
        frameon=False,
    )
    fig.supxlabel("Tamaño de entrada (KiB)")
    fig.supylabel("Mediana (ms, escala logarítmica)")
    fig.tight_layout(rect=(0.02, 0.02, 1, 0.87))
    fig.savefig(OUT / "escala.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    generar()
