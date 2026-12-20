Implement an odd clock divider with an overridable integer parameter NUM_DIV=5. Support odd divisors including 3, 5 and 7. Asynchronous active-low rst_n sets clk_div to 1. Use both input clock edges. Each high and low interval lasts NUM_DIV half cycles.

Use the following module interface:
module freq_divbyodd #(parameter NUM_DIV=5)(
    clk,
    rst_n,
    clk_div
);

    input clk;
    input rst_n;
    output clk_div;
Return only the complete Verilog module, including the header and endmodule.
