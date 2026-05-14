// Report: Contas Pagas no Ano
frappe.query_reports["Contas Pagas no Ano"] = {
	filters: [
		{
			fieldname: "year",
			label: __("Ano"),
			fieldtype: "Select",
			options: _get_year_options(),
			default: String(new Date().getFullYear()),
			reqd: 1,
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);

		if (data && data.bold) {
			value = `<strong>${value || ""}</strong>`;
		}

		// Highlight month header rows
		if (
			data &&
			data.bold &&
			data.party_name &&
			data.party_name.startsWith("──")
		) {
			value = `<span style="color:#5e64ff">${value}</span>`;
		}

		// Highlight grand total row
		if (data && data.party_name === "TOTAL GERAL") {
			value = `<span style="color:#e74c3c">${value || ""}</span>`;
		}

		return value;
	},

	get_chart_options: function (report) {
		// Keep the chart returned by the Python backend
		return report.chart;
	},
};

function _get_year_options() {
	const current = new Date().getFullYear();
	const years = [];
	for (let y = current; y >= current - 5; y--) {
		years.push(String(y));
	}
	return years.join("\n");
}
