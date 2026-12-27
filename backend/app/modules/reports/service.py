from . import repository


def get_report(report, term_id, page, status=None):
    result = repository.report_page(report, term_id, *page, status)
    if report == "statistics":
        for item in result["items"]:
            item["modes"] = [float(value) for value in item["modes"].split(",")] if item["modes"] else []
    return result
