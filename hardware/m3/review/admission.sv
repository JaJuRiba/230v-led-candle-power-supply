`timescale 1ms/1us
// Review RTL, not a safety interlock. Inputs other than the common kill
// are already conditioned and sampled externally (see admission.md).
module admission #(
  parameter integer OBS_TICKS = 28  // Must be >= 2. Last two samples must agree.
)(
  input wire clk, common_ok, arm,
  input wire [4:0] out_dead, out_good, fault,
  input wire frame_seq,
  input wire [4:0] current_valid, current_trip,
  output wire [4:0] run
);
  localparam [1:0] IDLE = 0, OBSERVE = 1, ISSUE = 2, HALTED = 3;
  reg [1:0] state;
  reg seen_arm_low, good_last, last_frame_seq;
  reg [4:0] accepted, trial, run_q;
  reg [$clog2(OBS_TICKS)-1:0] age;
  // The receiver commits exactly one coherent, newly acquired frame per tick.
  // A repeated sequence bit never extends permission, even if its payload
  // still reads healthy. Per-channel validity preserves fault selectivity.
  wire frame_fresh = frame_seq != last_frame_seq;
  wire [4:0] current_ok = {5{frame_fresh}} & current_valid & ~current_trip;
  wire [4:0] healthy = out_good & ~out_dead & ~fault & current_ok;
  wire [4:0] failed_accepted = accepted & ~healthy;
  wire [4:0] uncommanded = ~(accepted | trial);
  wire inactive_ok = (uncommanded & ~(out_dead & ~out_good & ~fault & current_ok)) == 0;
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
      last_frame_seq <= 0;
    end else begin
      last_frame_seq <= frame_seq;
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
          if ((failed_accepted != 0) || !inactive_ok || ((trial & (fault | ~current_ok)) != 0)) begin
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
