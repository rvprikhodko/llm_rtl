Implement an even clock divider. NUM_DIV defaults to 6 and supports even integers 2..32. Asynchronous active-low rst_n clears counter and clk_div. After release toggle clk_div every NUM_DIV/2 rising input edges.

Use the following module interface:
module freq_divbyeven(
    clk,
    rst_n,
    clk_div
);

    parameter NUM_DIV = 6;

    input clk;
    input rst_n;
    output clk_div;
Return only the complete Verilog module, including the header and endmodule.
