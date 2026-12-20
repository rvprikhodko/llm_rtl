Implement combinational sign-magnitude fixed-point subtraction a-b. Support 2 <= N <= 32 and 0 <= Q <= N-2. The MSB is the sign. The remaining bits encode magnitude in units of 2**(-Q). Both signed zeros represent zero. Saturate the exact result to +/-(2**(N-1)-1) units. Return all bits zero for zero. No scaling, rounding, latches or retained state.

Use the following module interface:
module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );
Return only the complete Verilog module, including the header and endmodule.
