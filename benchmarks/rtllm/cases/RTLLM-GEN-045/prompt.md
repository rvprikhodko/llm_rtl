Implement a simulation clock generator with `timescale 1ns/1ps. PERIOD in nanoseconds defaults to 10 and supports even values >=2. Initially clk=0, then toggle every PERIOD/2 ns.

Use the following module interface:
module clkgenerator (
    output reg clk
);

parameter PERIOD=10;
Return only the complete Verilog module, including the header and endmodule.
