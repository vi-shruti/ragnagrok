function checkProgress(taskId) {
    return new Promise((resolve, reject) => {
        $.ajax({
            method: 'GET',
            url: '/celery-task-get-progress/',
            data: { task_id: taskId },
            success: function (data) {
                console.log("CELERY: Success");
                // display_django_messages(data);
                if (data.state === 'SUCCESS') {
                    console.log("Celery data.task_id");
                    console.log(data.task_id);
                    resolve({
                        state: data.state,
                        result: data.result,
                        task_id: data.task_id,
                    });
                } else if (data.state === 'FAILURE') {
                    console.log("CELERY: Reject");
                    reject({
                        state: data.state,
                        error: data.error,
                        task_id: data.task_id,
                    });
                } else {
                    setTimeout(() => checkProgress(taskId).then(resolve).catch(reject), 3000);
                }
            }
        });
    });
}

