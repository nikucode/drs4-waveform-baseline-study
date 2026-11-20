module waveform_amplitude (
    input  logic        clk,
    input  logic        rst,
    input  logic        start,
    input  logic        sample_valid,
    output logic        sample_ready,
    input  logic [11:0] sample_in,
    output logic        result_valid,
    output logic [11:0] baseline_out,
    output logic [11:0] amplitude_out,
    output logic [6:0]  peak_index_out,
    output logic        peak_found
);

    typedef enum logic [2:0] {
        IDLE,
        BASE_START,
        BASE_ACQUIRE,
        SIGNAL_ACQUIRE,
        DONE
    } state_t;

    state_t state;
    logic baseline_start;
    logic baseline_sample_valid;
    logic baseline_sample_ready;
    logic baseline_result_valid;
    logic [11:0] baseline_result;

    logic [11:0] baseline_work;
    logic [11:0] amplitude_work;
    logic [6:0] peak_index_work;
    logic peak_found_work;
    logic [7:0] signal_count;
    logic signed [12:0] corrected_sample;

    baseline_mean baseline_core (
        .clk(clk),
        .rst(rst),
        .start(baseline_start),
        .sample_valid(baseline_sample_valid),
        .sample_ready(baseline_sample_ready),
        .sample_in(sample_in),
        .result_valid(baseline_result_valid),
        .baseline_out(baseline_result)
    );

    always_comb begin
        baseline_start = (state == BASE_START);
        baseline_sample_valid = (state == BASE_ACQUIRE) && sample_valid;
        sample_ready = 1'b0;
        if (state == BASE_ACQUIRE)
            sample_ready = baseline_sample_ready;
        else if (state == SIGNAL_ACQUIRE)
            sample_ready = 1'b1;
        result_valid = (state == DONE);
        corrected_sample = $signed({1'b0, sample_in})
                         - $signed({1'b0, baseline_work});
    end

    always_ff @(posedge clk) begin
        if (rst) begin
            state           <= IDLE;
            baseline_work   <= 12'd0;
            amplitude_work  <= 12'd0;
            peak_index_work <= 7'd0;
            peak_found_work <= 1'b0;
            signal_count    <= 8'd0;
            baseline_out    <= 12'd0;
            amplitude_out   <= 12'd0;
            peak_index_out  <= 7'd0;
            peak_found      <= 1'b0;
        end else begin
            case (state)
                IDLE: begin
                    if (start) begin
                        amplitude_work  <= 12'd0;
                        peak_index_work <= 7'd0;
                        peak_found_work <= 1'b0;
                        signal_count    <= 8'd0;
                        state           <= BASE_START;
                    end
                end

                BASE_START: begin
                    state <= BASE_ACQUIRE;
                end

                BASE_ACQUIRE: begin
                    if (baseline_result_valid) begin
                        baseline_work <= baseline_result;
                        signal_count  <= 8'd0;
                        state         <= SIGNAL_ACQUIRE;
                    end
                end

                SIGNAL_ACQUIRE: begin
                    if (sample_valid) begin
                        if (corrected_sample > 13'sd0 &&
                            (!peak_found_work ||
                             corrected_sample > $signed({1'b0, amplitude_work}))) begin
                            amplitude_work  <= corrected_sample[11:0];
                            peak_index_work <= signal_count[6:0];
                            peak_found_work <= 1'b1;
                        end

                        if (signal_count == 8'd127) begin
                            baseline_out <= baseline_work;
                            if (corrected_sample > 13'sd0 &&
                                (!peak_found_work ||
                                 corrected_sample > $signed({1'b0, amplitude_work}))) begin
                                amplitude_out  <= corrected_sample[11:0];
                                peak_index_out <= signal_count[6:0];
                                peak_found     <= 1'b1;
                            end else begin
                                amplitude_out  <= amplitude_work;
                                peak_index_out <= peak_index_work;
                                peak_found     <= peak_found_work;
                            end
                            signal_count <= 8'd128;
                            state        <= DONE;
                        end else begin
                            signal_count <= signal_count + 8'd1;
                        end
                    end
                end

                DONE: begin
                    state <= IDLE;
                end

                default: begin
                    state <= IDLE;
                end
            endcase
        end
    end

endmodule
