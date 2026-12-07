$(function () {
  var pieChart = null;
  var lineChart = null;

  // ---- CSRF: send Django's token with every unsafe AJAX request ----
  function getCookie(name) {
    var match = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]*)"));
    return match ? decodeURIComponent(match[2]) : null;
  }
  $.ajaxSetup({
    beforeSend: function (xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type)) {
        xhr.setRequestHeader("X-CSRFToken", $("input[name=csrfmiddlewaretoken]").first().val() || getCookie("csrftoken"));
      }
    }
  });

  // ---- Charts + month total + budget alerts ----
  function loadSummary() {
    $.getJSON(window.URLS.summary, function (data) {
      $("#month-total").text("₹" + data.month_total);

      var $alerts = $("#alerts").empty();
      data.alerts.forEach(function (msg) {
        $alerts.append('<div class="alert alert-warning py-2">⚠️ Over budget — ' + $("<div>").text(msg).html() + "</div>");
      });

      var pieLabels = data.categories.map(function (c) { return c.name; });
      var pieValues = data.categories.map(function (c) { return c.total; });
      if (pieChart) pieChart.destroy();
      pieChart = new Chart($("#pieChart"), {
        type: "pie",
        data: { labels: pieLabels, datasets: [{ data: pieValues }] }
      });

      var lineLabels = data.monthly.map(function (m) { return m.month; });
      var lineValues = data.monthly.map(function (m) { return m.total; });
      if (lineChart) lineChart.destroy();
      lineChart = new Chart($("#lineChart"), {
        type: "line",
        data: { labels: lineLabels, datasets: [{ label: "Spent (₹)", data: lineValues, tension: 0.3 }] },
        options: { plugins: { legend: { display: false } } }
      });
    });
  }

  // ---- Live filtering ----
  function filterParams() {
    return $.param({
      category: $("#f-category").val(),
      from: $("#f-from").val(),
      to: $("#f-to").val(),
      q: $("#f-q").val()
    });
  }
  function applyFilters() {
    var params = filterParams();
    $.getJSON(window.URLS.list + "?" + params, function (res) {
      $("#expense-table tbody").html(res.html);
      $("#filtered-total").text("₹" + res.total);
    });
    $("#export-link").attr("href", window.URLS.export + "?" + params);
  }
  var timer = null;
  $("#f-category, #f-from, #f-to").on("change", applyFilters);
  $("#f-q").on("keyup", function () {
    clearTimeout(timer);
    timer = setTimeout(applyFilters, 250); // debounce typing
  });

  // ---- Add expense (AJAX) ----
  $("#expense-form").on("submit", function (e) {
    e.preventDefault();
    var $form = $(this);
    $("#form-errors").text("");
    $.ajax({
      url: $form.attr("action"),
      type: "POST",
      data: $form.serialize(),
      success: function () {
        $form.find("[name=amount], [name=note]").val("");
        applyFilters();
        loadSummary();
      },
      error: function (xhr) {
        var errs = (xhr.responseJSON && xhr.responseJSON.errors) || {};
        var msgs = Object.keys(errs).map(function (k) { return k + ": " + errs[k].join(" "); });
        $("#form-errors").text(msgs.join(" | ") || "Something went wrong.");
      }
    });
  });

  // ---- Delete expense (AJAX, event delegation for dynamic rows) ----
  $("#expense-table").on("click", ".btn-delete", function () {
    if (!confirm("Delete this expense?")) return;
    var $row = $(this).closest("tr");
    $.post($(this).data("url"), function () {
      $row.fadeOut(200, function () { $(this).remove(); applyFilters(); });
      loadSummary();
    });
  });

  // ---- Set budget (AJAX) ----
  $("#budget-form").on("submit", function (e) {
    e.preventDefault();
    var $form = $(this);
    $.post($form.attr("action"), $form.serialize(), function () {
      loadSummary();
      var $btn = $form.find("button");
      $btn.text("Saved ✓");
      setTimeout(function () { $btn.text("Set"); }, 1200);
    });
  });

  loadSummary();
  applyFilters();
});
