module accu(input clk, rst_n, input [7:0] data_in, input valid_in,
            output reg valid_out, output reg [9:0] data_out);
  reg [1:0] count;
  reg [9:0] sum;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      valid_out <= 0;
      data_out <= 0;
      count <= 0;
      sum <= 0;
    end else begin
      valid_out <= valid_in && count == 3;
      if (valid_in) begin
        count <= count + 1;
        if (count == 3) begin
          data_out <= sum + data_in;
          sum <= 0;
        end else sum <= sum + data_in;
      end
    end
  end
endmodule
