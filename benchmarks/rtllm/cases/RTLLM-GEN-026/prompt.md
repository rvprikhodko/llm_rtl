Implement a one-hot ring counter. Asynchronous active-high reset sets out to 8'b00000001. Rotate toward the MSB on each positive edge, wrapping bit 7 to bit 0.

Use the following module interface:
module ring_counter (
    input wire clk,
    input wire reset,
    output reg [7:0] out
);
Return only the complete Verilog module, including the header and endmodule.
