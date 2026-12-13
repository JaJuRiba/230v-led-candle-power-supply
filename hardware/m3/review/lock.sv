`timescale 1ns/1ps
// Functional timing screen only. Stable supplies, clean edges, no recovery races.
module lock(input wire ov, inhibit, arm, output wire permit);
  wire clear_n;
  reg q;
  nor #(4.5) u401(clear_n,ov,inhibit);
  // U402 D and active-low preset tied high. Q is pin 5, not pin 3.
  always @(posedge arm or negedge clear_n)
    q <= clear_n ? 1'b1 : 1'b0;
  assign #(6.1) permit=q;
endmodule
