// Interface-only task stub. Implement the required behavior.
module freq_divbyeven(
    clk,
    rst_n,
    clk_div
);

    parameter NUM_DIV = 6;

    input clk;
    input rst_n;
    output clk_div;
assign clk_div = 'b0;
endmodule
