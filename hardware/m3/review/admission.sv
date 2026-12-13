`timescale 1ms/1us
// Review RTL, not a safety interlock. Inputs other than the common kill
// are already conditioned and sampled externally (see admission.md).
module admission #(
  parameter integer OBS_TICKS = 28  // Must be >= 2. Last two samples must agree.
)(
  input wire clk, common_ok, arm,
  input wire [4:0] out_dead, out_good, fault,
  output wire [4:0] run
);
  localparam [1:0] IDLE = 0, OBSERVE = 1, ISSUE = 2, HALTED = 3;
  reg [1:0] state;
  reg seen_arm_low, good_last;
  reg [4:0] accepted, trial, run_q;
  reg [$clog2(OBS_TICKS)-1:0] age;
  wire [4:0] healthy = out_good & ~out_dead & ~fault;
  wire [4:0] failed_accepted = accepted & ~healthy;
  wire [4:0] uncommanded = ~(accepted | trial);
  wire inactive_ok = (uncommanded & ~(out_dead & ~out_good & ~fault)) == 0;
  wire trial_good = (trial & healthy) == trial;
  wire [4:0] next_trial = (~accepted) & (accepted + 5'b00001);
  assign run = common_ok ? run_q : 5'b0;

  always @(posedge clk or negedge common_ok) begin
    if (!common_ok) begin
      state <= IDLE;
      seen_arm_low <= 0;
      accepted <= 0;
      trial <= 0;
      run_q <= 0;
      age <= 0;
      good_last <= 0;
    end else begin
      // A branch loss never reenables that branch in this session.
      accepted <= accepted & healthy;
      // Register each physical command; trial-to-accepted transfer must not
      // rely on a combinational OR of two independently changing flops.
      run_q <= (accepted & healthy) | trial;
      case (state)
        IDLE: begin
          seen_arm_low <= !arm;
          if (arm && seen_arm_low && inactive_ok) begin
            trial <= 5'b00001;
            run_q <= 5'b00001;
            age <= 0;
            good_last <= 0;
            state <= OBSERVE;
          end
        end
        OBSERVE: begin
          if ((failed_accepted != 0) || !inactive_ok || ((trial & fault) != 0)) begin
            trial <= 0;
            run_q <= accepted & healthy;
            state <= HALTED;
          end else if (age == OBS_TICKS-1) begin
            trial <= 0;
            state <= HALTED;
            if (good_last && trial_good) begin
              accepted <= accepted | trial;
              if ((accepted | trial) != 5'b11111)
                state <= ISSUE;
            end else
              run_q <= accepted;
          end else begin
            age <= age + 1'b1;
            good_last <= trial_good;
          end
        end
        ISSUE: begin
          if ((failed_accepted != 0) || !inactive_ok) begin
            state <= HALTED;
          end else begin
            // accepted is a nonempty prefix in ISSUE; select its next zero bit.
            trial <= next_trial;
            run_q <= accepted | next_trial;
            age <= 0;
            good_last <= 0;
            state <= OBSERVE;
          end
        end
        HALTED: begin
          // No new trial. Previously admitted healthy ports remain commanded.
          trial <= 0;
        end
        default: begin
          state <= HALTED;
          trial <= 0;
          accepted <= 0;
          run_q <= 0;
        end
      endcase
    end
  end
endmodule
