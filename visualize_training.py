import csv
import matplotlib.pyplot as plt
import os
import sys

def plot_loss(log_file="training_log.csv"):
    if not os.path.exists(log_file):
        print(f"Log file {log_file} not found. Run training first.")
        return

    epochs = []
    steps = []
    losses = []
    
    try:
        with open(log_file, 'r') as f:
            reader = csv.DictReader(f)
            global_step = 0
            for row in reader:
                epochs.append(int(row['Epoch']))
                losses.append(float(row['Loss']))
                steps.append(global_step)
                global_step += 1
                
        plt.figure(figsize=(10, 6))
        plt.plot(steps, losses, label='Training Loss')
        plt.xlabel('Steps')
        plt.ylabel('Loss')
        plt.title('Training Loss over Time')
        plt.grid(True)
        plt.legend()
        plt.savefig("training_loss_plot.png")
        print("Plot saved to training_loss_plot.png")
        # plt.show() # Uncomment if running locally with display
        
    except Exception as e:
        print(f"Error plotting: {e}")

if __name__ == "__main__":
    plot_loss()
