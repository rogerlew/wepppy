/**
 * @jest-environment jsdom
 */

describe("controlBase job status error handling", () => {
    let base;
    let button;
    const flushPromises = () => new Promise((resolve) => setTimeout(resolve, 0));

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <button id="btn_run" type="button">Run</button>
            <div id="rq_job"></div>
            <div id="info"></div>
            <div id="stacktrace"></div>
        `;

        await import("../control_base.js");

        base = window.controlBase();
        button = document.getElementById("btn_run");

        base.command_btn_id = "btn_run";
        base.rq_job = document.getElementById("rq_job");
        base.info = document.getElementById("info");
        base.stacktrace = document.getElementById("stacktrace");
        base.schedule_stacktrace_backfill = jest.fn();
        base.schedule_job_status_poll = jest.fn();
        base.stop_job_status_polling = jest.fn();
        base.should_continue_polling = jest.fn(() => true);
    });

    afterEach(() => {
        delete window.controlBase;
        delete window.url_for_run;
        delete window.site_prefix;
        document.body.innerHTML = "";
        jest.clearAllMocks();
    });

    test("task reset clears only the submitting form's feedback bodies", () => {
        document.body.innerHTML = `
            <form><div data-task-summary>Prior result</div><div data-task-summary>Prior link</div>
            <details data-stacktrace-panel><summary>Exceptions</summary>
            <pre data-stacktrace-body>Prior error</pre></details><input value="saved"></form>
            <form><div data-task-summary>Sibling result</div></form>`;
        base.form = document.forms[0];
        base.stacktrace = base.form.querySelector("details");
        base.clear_task_panels(base);
        expect(Array.from(base.form.querySelectorAll("[data-task-summary], [data-stacktrace-body]"),
            node => node.textContent)).toEqual(["", "", ""]);
        expect(base.form.querySelector("summary").textContent).toBe("Exceptions");
        expect(base.form.querySelector("input").value).toBe("saved");
        expect(document.forms[1].textContent).toBe("Sibling result");
    });

    test("old job details cannot refill the panel while a new submission is pending", async () => {
        let finish;
        window.WCHttp = { request: jest.fn(), getJson: () => new Promise(resolve => { finish = resolve; }) };
        base.rq_job_id = "old";
        base.handle_job_status_response(base, { status: "failed" });
        base.clear_task_panels(base);
        finish({ exc_info: "old exception" });
        await flushPromises();
        expect(base.stacktrace.textContent).toBe("");
        expect(base.info.textContent).toBe("");
    });

    test.each(['resolve', 'reject'])('late old-job status %s cannot replace the retry', async (mode) => {
        let resolveOld, rejectOld;
        const pending = new Promise((resolve,reject) => { resolveOld=resolve; rejectOld=reject; });
        const getJson=jest.fn().mockReturnValueOnce(pending).mockResolvedValueOnce({status:'started'});
        window.WCHttp={request:jest.fn(),getJson};
        base.rq_job_id='old-job';
        base.fetch_job_status(base);
        base.set_rq_job_id(base,'new-job');
        if(mode==='resolve') {resolveOld({status:'failed'});} else {rejectOld({status:500});}
        await flushPromises(); await flushPromises();
        expect(getJson).toHaveBeenCalledTimes(2);
        expect(getJson.mock.calls[1][0]).toContain('/new-job');
        expect(base.rq_job_status.status).toBe('started');
        expect(base._job_status_error).toBeNull();
        expect(document.getElementById('stacktrace').textContent).toBe('');
    });

    test.each(['resolve', 'reject'])('late old-job details %s cannot repopulate retry errors', async (mode) => {
        let resolveOld, rejectOld;
        const pending=new Promise((resolve,reject)=>{resolveOld=resolve;rejectOld=reject;});
        window.WCHttp={request:jest.fn(),getJson:jest.fn().mockReturnValueOnce(pending).mockResolvedValueOnce({status:'started'})};
        base.rq_job_id='old-job';
        base.triggerEvent=jest.fn();
        base.handle_job_status_response(base,{status:'failed'});
        base.set_rq_job_id(base,'new-job');
        if(mode==='resolve') {resolveOld({exc_info:'old failure'});} else {rejectOld({status:500});}
        await flushPromises(); await flushPromises();
        expect(base.rq_job_status.status).toBe('started');
        expect(document.getElementById('stacktrace').textContent).toBe('');
        expect(base.triggerEvent).not.toHaveBeenCalledWith('job:error',expect.anything());
    });

    test("re-enables command button when job status poll returns 502", () => {
        base.rq_job_id = "job-1";

        base.update_command_button_state(base);
        expect(button.disabled).toBe(true);

        base.handle_job_status_error(base, { status: 502, statusText: "Bad Gateway" });

        expect(base._job_status_error).toContain("502");
        expect(base.should_disable_command_button(base)).toBe(false);
        expect(button.disabled).toBe(false);
    });

    test("controller with neutral expiry does not dispatch a job failure", () => {
        base.rq_job_id = "expired-job";
        base.on_job_details_unavailable = jest.fn();
        base.pushResponseStacktrace = jest.fn();
        base.triggerEvent = jest.fn();

        base.handle_job_status_error(base, { status: 404 });

        expect(base.on_job_details_unavailable).toHaveBeenCalledTimes(1);
        expect(base.pushResponseStacktrace).not.toHaveBeenCalled();
        expect(base.triggerEvent).not.toHaveBeenCalled();
        expect(button.disabled).toBe(false);
    });

    test("keeps command button disabled for non-502 job status errors", () => {
        base.rq_job_id = "job-1";

        base.update_command_button_state(base);
        expect(button.disabled).toBe(true);

        base.handle_job_status_error(base, { status: 500, statusText: "Internal Server Error" });

        expect(base._job_status_error).toContain("500");
        expect(base.should_disable_command_button(base)).toBe(true);
        expect(button.disabled).toBe(true);
    });

    test("deferred status stops polling and enables ordinary resubmission", () => {
        const deferredBase = window.controlBase();
        deferredBase.command_btn_id = "btn_run";
        deferredBase.rq_job = document.getElementById("rq_job");
        deferredBase.rq_job_id = "job-deferred";
        deferredBase.rq_job_status = { status: "deferred" };

        deferredBase.update_command_button_state(deferredBase);

        expect(deferredBase.should_continue_polling(deferredBase, "deferred")).toBe(false);
        expect(deferredBase.should_disable_command_button(deferredBase)).toBe(false);
        expect(button.disabled).toBe(false);
    });

    test("deferred status dispatches the retryable lifecycle event", () => {
        const retryable = jest.fn();
        base.form = document.body;
        base.form.addEventListener("job:retryable", retryable);
        base.rq_job_id = "job-deferred";

        base.handle_job_status_response(base, { status: "deferred", job_id: "job-deferred" });

        expect(retryable).toHaveBeenCalledTimes(1);
        expect(retryable.mock.calls[0][0].detail).toEqual(expect.objectContaining({
            status: "deferred",
            job_id: "job-deferred"
        }));
    });

    test("renders error detail in job status panel", () => {
        base.rq_job_id = "job-1";

        base.handle_job_status_error(base, {
            status: 401,
            statusText: "Unauthorized",
            detail: "Authentication required."
        });

        expect(base.rq_job.innerHTML).toContain("Authentication required.");
    });

    test("set_rq_job_id mirrors canonical controller job_id", () => {
        base.fetch_job_status = jest.fn();
        base.render_job_status = jest.fn();
        base.render_job_hint = jest.fn();
        base.update_command_button_state = jest.fn();
        base.manage_status_stream = jest.fn();
        base.reset_status_spinner = jest.fn();

        base.set_rq_job_id(base, "job-42");
        expect(base.job_id).toBe("job-42");
        expect(base.rq_job_id).toBe("job-42");

        base.set_rq_job_id(base, null);
        expect(base.job_id).toBeNull();
        expect(base.rq_job_id).toBeNull();
    });

    test("set_rq_job_id mirrors normalized job id values", () => {
        base.fetch_job_status = jest.fn();
        base.render_job_status = jest.fn();
        base.render_job_hint = jest.fn();
        base.update_command_button_state = jest.fn();
        base.manage_status_stream = jest.fn();
        base.reset_status_spinner = jest.fn();

        base.set_rq_job_id(base, "  job-42  ");
        expect(base.job_id).toBe("job-42");
        expect(base.rq_job_id).toBe("job-42");

        base.set_rq_job_id(base, "   ");
        expect(base.job_id).toBeNull();
        expect(base.rq_job_id).toBeNull();
    });

    test("set_rq_job_id same-id fast path keeps mirrored job_id synced", () => {
        base.fetch_job_status = jest.fn();
        base.render_job_status = jest.fn();
        base.render_job_hint = jest.fn();
        base.update_command_button_state = jest.fn();
        base.manage_status_stream = jest.fn();
        base.reset_status_spinner = jest.fn();

        base.set_rq_job_id(base, "job-fast");
        base.fetch_job_status.mockClear();

        base.set_rq_job_id(base, "job-fast");
        expect(base.job_id).toBe("job-fast");
        expect(base.rq_job_id).toBe("job-fast");
        expect(base.fetch_job_status).toHaveBeenCalledTimes(1);
    });

    test("set_rq_job_id does not re-dispatch completion for the same finished job id", () => {
        base.poll_completion_event = "JOB_DONE_EVENT";
        base.triggerEvent = jest.fn();
        base.should_continue_polling = jest.fn(() => false);
        base.fetch_job_status = jest.fn((self) => {
            self.handle_job_status_response(self, { status: "finished" });
        });

        base.set_rq_job_id(base, "job-finished-1");
        base.set_rq_job_id(base, "job-finished-1");

        const completionEvents = base.triggerEvent.mock.calls.filter((call) => call[0] === "JOB_DONE_EVENT");
        expect(completionEvents).toHaveLength(1);
    });

    test("retries polling with session token after 401 and reuses auth mode", async () => {
        const unauthenticatedError = {
            name: "HttpError",
            status: 401,
            statusText: "Unauthorized",
            detail: "Authentication required."
        };

        const getJsonMock = jest.fn().mockRejectedValueOnce(unauthenticatedError);
        const requestWithSessionTokenMock = jest.fn()
            .mockResolvedValueOnce({ body: { status: "started" } })
            .mockResolvedValueOnce({ body: { status: "finished" } });

        window.WCHttp = {
            request: jest.fn(),
            getJson: getJsonMock,
            requestWithSessionToken: requestWithSessionTokenMock
        };

        base.should_continue_polling = jest.fn(() => false);
        base.rq_job_id = "job-1";

        base.fetch_job_status(base);
        await flushPromises();
        await flushPromises();

        expect(getJsonMock).toHaveBeenCalledTimes(1);
        expect(requestWithSessionTokenMock).toHaveBeenCalledTimes(1);
        expect(requestWithSessionTokenMock).toHaveBeenCalledWith(
            "/rq-engine/api/jobstatus/job-1",
            expect.objectContaining({
                method: "GET",
                params: expect.objectContaining({ _: expect.any(Number) })
            })
        );
        expect(base._job_status_poll_use_auth).toBe(true);
        expect(base.rq_job_status.status).toBe("started");

        base.fetch_job_status(base);
        await flushPromises();
        await flushPromises();

        expect(getJsonMock).toHaveBeenCalledTimes(1);
        expect(requestWithSessionTokenMock).toHaveBeenCalledTimes(2);
        expect(base.rq_job_status.status).toBe("finished");
    });

    test("pushResponseStacktrace writes exception message into summary panel", () => {
        base.pushResponseStacktrace(base, {
            error: { message: "Job failed." },
            stacktrace: [
                "Traceback (most recent call last):",
                "  File \"/workdir/wepppy/wepppy/soils/ssurgo/ssurgo.py\", line 339, in _makeSOAPrequest",
                "    raise SsurgoRequestError(message) from exc",
                "wepppy.soils.ssurgo.ssurgo.SsurgoRequestError: https://sdmdataaccess.nrcs.usda.gov SSURGO API is not available. Try again later."
            ]
        });

        expect(document.getElementById("info").textContent).toBe(
            "https://sdmdataaccess.nrcs.usda.gov SSURGO API is not available. Try again later."
        );
        expect(document.getElementById("stacktrace").textContent).toContain(
            "wepppy.soils.ssurgo.ssurgo.SsurgoRequestError"
        );
    });

    test("submission errors can keep the report while exposing their details", () => {
        const summary = document.getElementById("info");
        summary.innerHTML = "<table><tbody><tr><td>Applied land use</td></tr></tbody></table>";

        base.pushResponseStacktrace(base, { error: { message: "Retry submission." } }, {
            preserveSummary: true
        });

        expect(summary.querySelector("td").textContent).toBe("Applied land use");
        expect(document.getElementById("stacktrace").textContent).toContain("Retry submission.");
    });

    test("poll failure surfaces the complete ESDAC batch reason in the interface", async () => {
        const diagnostic = "ESDAC soil batch rejected 21 location(s) (TopoAZ: 73, 72, 22, 62, 23, 31, 52, 61, 91, 43, +11 more); reasons: source.categorical.empty[field=fao90lev1, count=21, raw_value=[\"24\",\"\",\"No information\"]]; report: soil_quality.json";
        window.WCHttp = {
            getJson: jest.fn().mockResolvedValue({
                status: "failed",
                exc_info: [
                    "Traceback (most recent call last):",
                    "  File \"/workdir/wepppy/wepppy/eu/soils/soil_build.py\", line 292, in build_esdac_soils",
                    "    _raise_batch_error(rejected, report_path, status_channel=status_channel)",
                    `wepppy.eu.soils.soil_build.ESDACSoilBatchError: ${diagnostic}`
                ].join("\n")
            }),
            request: jest.fn(),
            requestWithSessionToken: jest.fn()
        };
        base.rq_job_id = "job-esdac-rejected";
        base.triggerEvent = jest.fn();
        base.should_continue_polling = jest.fn(() => false);

        base.handle_job_status_response(base, {
            job_id: "job-esdac-rejected",
            status: "failed"
        });
        await flushPromises();
        await flushPromises();

        expect(window.WCHttp.getJson).toHaveBeenCalledWith(
            "/rq-engine/api/jobinfo/job-esdac-rejected",
            { params: undefined }
        );
        expect(document.getElementById("info").textContent).toBe(diagnostic);
        expect(document.getElementById("stacktrace").textContent).toContain(
            `ESDACSoilBatchError: ${diagnostic}`
        );
    });

    test("renders controlled jobinfo guidance and error id without traceback", async () => {
        const guidance = "Increase the breach distance and build channels again.";
        window.WCHttp = {
            getJson: jest.fn().mockResolvedValue({
                status: "failed",
                error: {
                    code: "wbt_unresolved_depressions",
                    message: guidance,
                    details: {
                        unresolved_depression_count: 3,
                        search_distance_m: 1000,
                        search_distance_cells: 33
                    }
                },
                error_id: "controlled-123",
                exc_info: null
            }),
            request: jest.fn(),
            requestWithSessionToken: jest.fn()
        };
        base.rq_job_id = "job-controlled";
        base.triggerEvent = jest.fn();
        base.should_continue_polling = jest.fn(() => false);

        base.handle_job_status_response(base, {
            job_id: "job-controlled",
            status: "failed"
        });
        await flushPromises();
        await flushPromises();

        expect(window.WCHttp.getJson).toHaveBeenCalledWith(
            "/rq-engine/api/jobinfo/job-controlled",
            { params: undefined }
        );
        expect(
            document.querySelector("#info .wc-control__error-card")
                .getAttribute("role")
        ).toBe("alert");
        expect(document.getElementById("info").textContent).toContain(guidance);
        const metadataItems = Array.from(
            document.querySelectorAll("#info .wc-control__error-meta-item")
        ).map((item) => item.textContent);
        expect(metadataItems).toEqual([
            "Breach distance1,000 m",
            "Unresolved depressions3",
            "Error IDcontrolled-123"
        ]);
        expect(
            document.querySelector("#info .wc-control__error-id").textContent
        ).toBe("controlled-123");
        expect(document.getElementById("stacktrace").textContent).toBe("");
        expect(document.getElementById("stacktrace").hidden).toBe(true);
    });

    test("pushResponseStacktrace links clearing-lock docs with site prefix from url_for_run", () => {
        const urlForRun = jest.fn(() => "/weppcloud/usersum/doc/usersum.weppcloud.clearing_locks");
        window.url_for_run = urlForRun;

        base.pushResponseStacktrace(base, {
            error: { message: "Job failed." },
            stacktrace: [
                "Traceback (most recent call last):",
                "lock() called on an already locked nodb"
            ]
        });

        expect(urlForRun).toHaveBeenCalledWith("usersum/doc/usersum.weppcloud.clearing_locks", { runId: "", config: "" });
        expect(document.getElementById("stacktrace").innerHTML).toContain(
            'href="/weppcloud/usersum/doc/usersum.weppcloud.clearing_locks"'
        );
    });
});
