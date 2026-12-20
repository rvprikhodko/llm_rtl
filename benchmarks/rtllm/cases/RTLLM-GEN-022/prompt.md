Implement a synthesizable binary32 multiplier. Round to nearest, ties to even. Preserve subnormals including gradual underflow. Overflow yields signed infinity. For NaN inputs or zero times infinity return 32'h7FC00000. Otherwise sign is a[31] XOR b[31], including signed zeros. Asynchronous active-high rst clears z and cancels pending work. Sample a,b only on rising edges E0,E8,E16,... starting at reset release. Update z on E7,E15,E23,... respectively and hold z between results.

Use the following module interface:
module float_multi(clk, rst, a, b, z);


input clk, rst;
input [31:0] a, b;
output reg [31:0] z;
Return only the complete Verilog module, including the header and endmodule.
