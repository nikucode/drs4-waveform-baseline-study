`timescale 1ns/1ps

module tb_waveform_amplitude;
    logic clk = 1'b0;
    logic rst = 1'b0;
    logic start = 1'b0;
    logic sample_valid = 1'b0;
    logic sample_ready;
    logic [11:0] sample_in = 12'd0;
    logic result_valid;
    logic [11:0] baseline_out;
    logic [11:0] amplitude_out;
    logic [6:0] peak_index_out;
    logic peak_found;

    integer baseline_samples [0:49];
    integer signal_samples [0:127];
    integer input_fd;
    integer output_fd;
    integer scan_status;
    integer expected_baseline;
    integer expected_amplitude;
    integer expected_index;
    integer expected_found;
    integer index;
    integer blocks_checked = 0;
    reg [1023:0] vector_path;
    reg [1023:0] output_path;

    waveform_amplitude dut (
        .clk(clk), .rst(rst), .start(start),
        .sample_valid(sample_valid), .sample_ready(sample_ready),
        .sample_in(sample_in), .result_valid(result_valid),
        .baseline_out(baseline_out), .amplitude_out(amplitude_out),
        .peak_index_out(peak_index_out), .peak_found(peak_found)
    );

    always #5 clk = ~clk;

    task automatic fail(input string message);
        begin
            $display("FAIL: %s", message);
            $fatal(1);
        end
    endtask

    task automatic apply_reset;
        begin
            @(negedge clk);
            rst = 1'b1;
            start = 1'b0;
            sample_valid = 1'b0;
            @(posedge clk);
            #1;
            if (sample_ready !== 1'b0 || result_valid !== 1'b0 ||
                baseline_out !== 12'd0 || amplitude_out !== 12'd0 ||
                peak_index_out !== 7'd0 || peak_found !== 1'b0)
                fail("reset no limpio la interfaz");
            @(negedge clk);
            rst = 1'b0;
        end
    endtask

    task automatic start_transaction;
        begin
            @(negedge clk);
            start = 1'b1;
            sample_valid = 1'b1;
            sample_in = 12'd4095;
            @(posedge clk);
            #1;
            if (sample_ready !== 1'b0)
                fail("el ciclo start consumio una muestra");
            @(negedge clk);
            start = 1'b0;
            sample_valid = 1'b0;
            while (sample_ready !== 1'b1) begin
                @(posedge clk);
                #1;
            end
        end
    endtask

    task automatic send_baseline(input integer count, input integer with_stalls);
        integer sent;
        begin
            sent = 0;
            while (sent < count) begin
                if (with_stalls && sent > 0 && (sent % 9) == 0) begin
                    @(negedge clk);
                    sample_valid = 1'b0;
                    start = 1'b1;
                    @(posedge clk);
                    #1;
                    if (sample_ready !== 1'b1)
                        fail("pausa de baseline altero ready");
                    @(negedge clk);
                    start = 1'b0;
                end
                @(negedge clk);
                sample_in = baseline_samples[sent][11:0];
                sample_valid = 1'b1;
                @(posedge clk);
                #1;
                if (sent < 49 && sample_ready !== 1'b1)
                    fail("baseline termino antes de 50 transferencias");
                sent = sent + 1;
                @(negedge clk);
                sample_valid = 1'b0;
            end
        end
    endtask

    task automatic send_signal(input integer with_stalls);
        integer sent;
        begin
            // Presentamos la primera muestra antes de ready y la conservamos.
            sample_in = signal_samples[0][11:0];
            sample_valid = 1'b1;
            while (sample_ready !== 1'b1) begin
                @(posedge clk);
                #1;
            end
            @(posedge clk);
            #1;
            sent = 1;
            @(negedge clk);
            sample_valid = 1'b0;

            while (sent < 128) begin
                if (with_stalls && (sent % 11) == 0) begin
                    @(negedge clk);
                    sample_valid = 1'b0;
                    start = 1'b1;
                    sample_in = 12'd4095;
                    @(posedge clk);
                    #1;
                    if (sample_ready !== 1'b1)
                        fail("pausa de senal altero ready");
                    @(negedge clk);
                    start = 1'b0;
                end
                @(negedge clk);
                sample_in = signal_samples[sent][11:0];
                sample_valid = 1'b1;
                @(posedge clk);
                #1;
                if (sent < 127 && sample_ready !== 1'b1)
                    fail("senal termino antes de 128 transferencias");
                sent = sent + 1;
                @(negedge clk);
                sample_valid = 1'b0;
            end
        end
    endtask

    task automatic check_result(input integer record_output);
        integer held_baseline;
        integer held_amplitude;
        integer held_index;
        integer held_found;
        begin
            if (result_valid !== 1'b1 || sample_ready !== 1'b0)
                fail("protocolo DONE incorrecto");
            if (baseline_out !== expected_baseline[11:0] ||
                amplitude_out !== expected_amplitude[11:0] ||
                peak_index_out !== expected_index[6:0] ||
                peak_found !== expected_found[0:0])
                fail("resultado de amplitud incorrecto");
            if (record_output)
                $fdisplay(output_fd, "%0d %0d %0d %0d", baseline_out,
                          amplitude_out, peak_index_out, peak_found);
            held_baseline = baseline_out;
            held_amplitude = amplitude_out;
            held_index = peak_index_out;
            held_found = peak_found;

            // Una entrada durante DONE no se acepta.
            sample_valid = 1'b1;
            sample_in = 12'd4095;
            @(posedge clk);
            #1;
            if (result_valid !== 1'b0 || sample_ready !== 1'b0)
                fail("result_valid no duro exactamente un ciclo");
            if (baseline_out !== held_baseline[11:0] ||
                amplitude_out !== held_amplitude[11:0] ||
                peak_index_out !== held_index[6:0] ||
                peak_found !== held_found[0:0])
                fail("las salidas no permanecieron estables");
            @(negedge clk);
            sample_valid = 1'b0;
        end
    endtask

    task automatic run_transaction(input integer record_output);
        begin
            start_transaction();
            send_baseline(50, 1);
            if (sample_ready !== 1'b0)
                fail("se aceptaria senal antes de baseline valido");
            send_signal(1);
            check_result(record_output);
        end
    endtask

    task automatic test_resets;
        integer j;
        begin
            // Reset durante baseline.
            start_transaction();
            send_baseline(4, 0);
            @(negedge clk);
            rst = 1'b1;
            @(posedge clk);
            #1;
            if (sample_ready || result_valid)
                fail("reset durante baseline fallo");
            @(negedge clk);
            rst = 1'b0;

            // Reset en la espera entre baseline y senal.
            start_transaction();
            send_baseline(50, 0);
            if (sample_ready !== 1'b0)
                fail("no se observo espera baseline-senal");
            rst = 1'b1;
            @(posedge clk);
            #1;
            if (sample_ready || result_valid)
                fail("reset durante espera fallo");
            @(negedge clk);
            rst = 1'b0;

            // Reset durante senal.
            start_transaction();
            send_baseline(50, 0);
            sample_in = 12'd1000;
            sample_valid = 1'b1;
            while (sample_ready !== 1'b1) begin
                @(posedge clk);
                #1;
            end
            for (j = 0; j < 4; j = j + 1)
                @(posedge clk);
            @(negedge clk);
            sample_valid = 1'b0;
            rst = 1'b1;
            @(posedge clk);
            #1;
            if (sample_ready || result_valid)
                fail("reset durante senal fallo");
            @(negedge clk);
            rst = 1'b0;
        end
    endtask

    initial begin
        apply_reset();
        test_resets();

        if (!$value$plusargs("VECTORS=%s", vector_path) ||
            !$value$plusargs("OUTPUT=%s", output_path))
            fail("faltan VECTORS y OUTPUT");
        input_fd = $fopen(vector_path, "r");
        output_fd = $fopen(output_path, "w");
        if (input_fd == 0 || output_fd == 0)
            fail("no se pudieron abrir archivos de verificacion");

        scan_status = $fscanf(input_fd, "%d %d %d %d", expected_baseline,
                              expected_amplitude, expected_index, expected_found);
        while (scan_status == 4) begin
            for (index = 0; index < 50; index = index + 1)
                if ($fscanf(input_fd, "%d", baseline_samples[index]) != 1)
                    fail("vector baseline incompleto");
            for (index = 0; index < 128; index = index + 1)
                if ($fscanf(input_fd, "%d", signal_samples[index]) != 1)
                    fail("vector de senal incompleto");
            run_transaction(1);
            blocks_checked = blocks_checked + 1;
            scan_status = $fscanf(input_fd, "%d %d %d %d", expected_baseline,
                                  expected_amplitude, expected_index, expected_found);
        end
        $fclose(input_fd);
        $fclose(output_fd);

        // Reset durante resultado, usando una transaccion conocida.
        for (index = 0; index < 50; index = index + 1)
            baseline_samples[index] = 100;
        for (index = 0; index < 128; index = index + 1)
            signal_samples[index] = 100;
        expected_baseline = 100;
        expected_amplitude = 0;
        expected_index = 0;
        expected_found = 0;
        start_transaction();
        send_baseline(50, 0);
        send_signal(0);
        if (result_valid !== 1'b1)
            fail("precondicion reset en DONE fallo");
        rst = 1'b1;
        @(posedge clk);
        #1;
        if (result_valid || baseline_out || amplitude_out ||
            peak_index_out || peak_found)
            fail("reset durante resultado fallo");

        $display("PASS: protocolo integrado y %0d bloques externos", blocks_checked);
        $finish;
    end

endmodule
