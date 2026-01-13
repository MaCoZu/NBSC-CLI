import matplotlib.dates as mdates
import matplotlib.pyplot as plt


def visulaize_pmi(pmi_data):
    """"""
    plt.style.use("Solarize_Light2")

    x = [t[0] for t in pmi_data]
    y = [t[1] for t in pmi_data]

    fig, ax = plt.subplots()
    ax.plot(x, y)

    # Show only years (January) as major ticks
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # Show months as minor ticks (no labels)
    ax.xaxis.set_minor_locator(mdates.MonthLocator())

    # Rotate if needed
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=90, ha="center")

    ax.set_ylim([min(y) - 1, max(y) + 1])
    # ax.axhline(y=50, color="g", linestyle="-", alpha=0.3)
    ax.set_xlabel("Date")
    ax.set_ylabel("PMI")

    plt.tight_layout()
    return plt.show()
