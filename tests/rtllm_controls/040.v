module pulse_detect(input clk, rst_n, data_in, output reg data_out);
  reg [1:0] prev;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      prev <= 0;
      data_out <= 0;
    end else begin
      prev <= {prev[0], data_in};
      data_out <= (prev == 2'b01 && !data_in);
    end
  end
endmodule
